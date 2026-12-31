# A086 平台上传操作清单

## 需要先补的两项

1. README 已填写组号 A086。
2. 把 `public/methods/a086_speaker_anonymization.json` 中的 `https://YOUR_PUBLIC_DOMAIN/process` 换成实际可从公网访问的 HTTPS 接口。

## GitHub 操作

1. 打开 https://github.com/lym-lab/algorithm_research_frontend 。
2. 点击右上角 **Fork**，Owner 选择自己的 GitHub 账号，创建同名 Fork。
3. 克隆自己的 Fork：

```bash
git clone https://github.com/YOUR_ACCOUNT/algorithm_research_frontend.git
cd algorithm_research_frontend
git switch -c group_A086_a086_submission
```

4. 将本文件夹中的 `README.md`、`public/methods/`、`public/samples/` 和 `algorithms/` 复制到 Fork 根目录，保留平台原有的 `image_watermark.json`、`audio_marker.json` 和 `index.json` 条目。
5. 在根目录执行：

```bash
npm install
npm test
npm run build
```

6. 检查没有权重、密钥、虚拟环境、上传任务文件后提交：

```bash
git add README.md public/methods public/samples algorithms .gitignore
git commit -m "Add A086 speaker anonymization method"
git push -u origin group_A086_a086_submission
```

7. 在 Fork 页面点击 **Contribute → Open pull request**，目标仓库选择 `lym-lab/algorithm_research_frontend`，目标分支选择 `main`，来源选择刚推送的分支。
8. PR 标题填写：`第A086组-Exploring VQ-VAE with Prosody Parameters for Speaker Anonymization`。
9. PR 正文写明方法 ID、README 链接、接口地址、已验证环境和已知限制，提交后保持 PR 打开，不要自行合并。

## 接口上线前检查

```bash
curl https://YOUR_PUBLIC_DOMAIN/health
```

应返回 `ready: true`。平台适配器运行时还要设置 `VQANON_PROJECT_ROOT`，指向实际的 `speech-recognition-course` 源码根目录，不能只上传平台前端仓库。平台浏览器还会向 `/process` 发送 `multipart/form-data`，接口必须支持 HTTPS、CORS，并返回：

```json
{"artifacts":[{"kind":"audio","label":"匿名语音","filename":"anonymous.wav","url":"https://.../files/.../output.wav"}]}
```

当前答辩用的 SSH 隧道 `http://127.0.0.1:18767/` 只能给本机演示，不能作为平台接口地址。


