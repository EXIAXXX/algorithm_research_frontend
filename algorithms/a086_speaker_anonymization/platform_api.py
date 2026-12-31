"""HTTP adapter for the algorithm research platform.

The platform sends multipart/form-data to POST /process with fields:
  audio, method_id, parameters (JSON string)

Run this service on the same host as the model. Put it behind an HTTPS reverse
proxy before publishing the endpoint in public/methods/*.json.
"""
from __future__ import annotations

import io
import json
import mimetypes
import os
import subprocess
import sys
import time
import uuid
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(os.environ.get("VQANON_PROJECT_ROOT", Path(__file__).resolve().parents[3])).resolve()
CHECKPOINT = Path(os.environ.get("VQANON_CHECKPOINT", ROOT / "weights" / "model.pt")).resolve()
POOL = Path(os.environ.get("VQANON_POOL", ROOT / "weights" / "speaker_pool.pt")).resolve()
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
PORT = int(os.environ.get("PORT", "8780"))
MAX_BYTES = 25 * 1024 * 1024
MAX_SECONDS = 30
RUNS = Path(os.environ.get("VQANON_RUNS", ROOT / "runs")).resolve()
RUNS.mkdir(parents=True, exist_ok=True)


def json_bytes(value: dict) -> bytes:
    return json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")


def parse_multipart(content_type: str, body: bytes) -> dict[str, tuple[str, bytes]]:
    message = BytesParser(policy=policy.default).parsebytes(
        f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("ascii") + body
    )
    if not message.is_multipart():
        raise ValueError("请求必须是 multipart/form-data。")
    fields: dict[str, tuple[str, bytes]] = {}
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if name:
            fields[name] = (part.get_filename() or "", part.get_payload(decode=True) or b"")
    return fields


def cors(handler: BaseHTTPRequestHandler) -> None:
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type")


class Handler(BaseHTTPRequestHandler):
    server_version = "A086SpeakerAnonymization/1.0"

    def log_message(self, fmt: str, *args) -> None:
        print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {fmt % args}", flush=True)

    def send_json(self, status: int, payload: dict) -> None:
        data = json_bytes(payload)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        cors(self)
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        cors(self)
        self.end_headers()

    def do_GET(self) -> None:
        path = unquote(urlsplit(self.path).path)
        if path == "/health":
            ready = CHECKPOINT.is_file() and POOL.is_file()
            return self.send_json(200 if ready else 503, {
                "ready": ready,
                "method_id": "a086_speaker_anonymization",
                "checkpoint": CHECKPOINT.name,
            })
        if path.startswith("/files/"):
            parts = path.split("/")
            if len(parts) != 4 or not parts[2] or parts[3] != "output.wav":
                return self.send_error(404)
            output = (RUNS / parts[2] / "output.wav").resolve()
            if not output.is_relative_to(RUNS) or not output.is_file():
                return self.send_error(404)
            data = output.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Content-Disposition", 'inline; filename="anonymous.wav"')
            cors(self)
            self.end_headers()
            self.wfile.write(data)
            return
        return self.send_error(404)

    def do_POST(self) -> None:
        if urlsplit(self.path).path != "/process":
            return self.send_error(404)
        run_dir: Path | None = None
        try:
            if not CHECKPOINT.is_file() or not POOL.is_file():
                raise RuntimeError("模型权重或说话人池未配置。")
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BYTES + 1024 * 1024:
                raise ValueError("上传文件不得超过 25 MiB。")
            content_type = self.headers.get("Content-Type", "")
            if not content_type.lower().startswith("multipart/form-data;"):
                raise ValueError("请求格式必须是 multipart/form-data。")
            fields = parse_multipart(content_type, self.rfile.read(length))
            filename, audio = fields.get("audio", ("", b""))
            suffix = Path(filename).suffix.lower()
            if suffix not in {".wav", ".flac"} or not audio:
                raise ValueError("请选择 WAV 或 FLAC 音频。")
            if len(audio) > MAX_BYTES:
                raise ValueError("上传文件不得超过 25 MiB。")
            raw_parameters = fields.get("parameters", ("", b"{}"))[1].decode("utf-8")
            parameters = json.loads(raw_parameters)
            strategy = parameters.get("f0_strategy", "random")
            if strategy not in {"original", "random", "target_mean"}:
                raise ValueError("f0_strategy 必须是 original、random 或 target_mean。")
            seed = int(parameters.get("seed", 42))
            if not 0 <= seed <= 2**31 - 1:
                raise ValueError("seed 超出允许范围。")

            run_id = str(uuid.uuid4())
            run_dir = RUNS / run_id
            run_dir.mkdir(parents=True)
            input_path = run_dir / f"input{suffix}"
            output_path = run_dir / "output.wav"
            input_path.write_bytes(audio)
            command = [sys.executable, "-m", "vqanon.cli", "infer",
                       "--input", str(input_path), "--checkpoint", str(CHECKPOINT),
                       "--pool", str(POOL), "--f0-strategy", strategy, "--seed", str(seed),
                       "--max-seconds", str(MAX_SECONDS), "--device", "auto",
                       "--compare-audio", "--output", str(output_path)]
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                       encoding="utf-8", errors="replace", timeout=900)
            if completed.returncode != 0 or not output_path.is_file():
                detail = (completed.stderr or completed.stdout).strip().splitlines()
                raise RuntimeError(detail[-1] if detail else "模型推理失败。")
            base = PUBLIC_BASE_URL or f"http://{self.headers.get('Host', 'localhost')}"
            return self.send_json(200, {
                "message": "语音匿名化处理完成。",
                "artifacts": [{
                    "kind": "audio",
                    "label": "匿名语音",
                    "filename": "anonymous.wav",
                    "url": f"{base}/files/{run_id}/output.wav",
                }],
            })
        except (ValueError, UnicodeError, json.JSONDecodeError) as error:
            return self.send_json(400, {"error": str(error)})
        except subprocess.TimeoutExpired:
            return self.send_json(504, {"error": "推理超时，请换用更短的音频。"})
        except Exception as error:
            return self.send_json(500, {"error": str(error)})
        finally:
            if run_dir is not None:
                for item in run_dir.glob("input.*"):
                    item.unlink(missing_ok=True)


def main() -> None:
    print(f"A086 platform API listening on 0.0.0.0:{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()


