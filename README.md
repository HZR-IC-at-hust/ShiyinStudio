# 拾音 Studio

Windows 桌面 K 歌录音室。导入歌曲，分离伴奏，匹配歌词，录制并调整自己的翻唱。

## 使用

从 Releases 下载 Windows x64 单文件 EXE，内含模型。建议戴耳机，避免麦克风重复录入伴奏。

1. 导入本地音频。已有伴奏直接使用；原唱可点「AI 去人声」。可单独保存伴奏和原唱人声。
2. 导入同名 LRC/SRT，或通过「QQ 音乐找词」搜索并应用同步歌词。F11 全屏。
3. 选择麦克风和播放设备，开始录音。停止后点「回听作品」，边听边调录后混音比例。左端只听伴奏，右端只听自己，居中保留两轨的原始增益。
4. 「保存双轨」生成可继续调整的 `.syin`；「保存作品」导出 FLAC 或 96–320 kbps MP3。成品不保留独立音轨。

音频处理在本地完成。在线查词会向 QQ 音乐发送检索词或歌曲标识，服务可用性受第三方接口影响。仅处理有权使用的音频与歌词。分离可能残留混响或和声。

## 从源码构建

Windows x64、Python 3.13（含 Tk）、Git Bash。在仓库根目录执行：

```bash
python -m venv env
env/Scripts/python -m pip install -r requirements.txt
bash build.sh
```

构建脚本下载并校验 UVR-MDX-NET-Inst HQ 3，模型来源与许可见 [MODEL_LICENSE.txt](MODEL_LICENSE.txt)。也可提前将模型放在根目录并命名为 `inst.onnx`。运行 `env/Scripts/python mix_test.py` 可验证混音与双轨工程读写。
