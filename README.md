# Xóa logo Gemini trên ảnh và video

Skill cho Claude Code: xóa logo ngôi sao Gemini ở góc ảnh và video bạn tạo bằng Gemini, Google Flow, Nano Banana, Veo. Chia sẻ bởi **Nhật Dương – Xóa mù AI**.

| Video | Ảnh |
|---|---|
| ![Video trước và sau](docs/video-truoc-sau.png) | ![Ảnh trước và sau](docs/anh-truoc-sau.png) |

## Cài đặt
Dán câu này vào Claude Code:

```
Cài skill xoa-logo-gemini từ https://github.com/Annie-246/xoa-logo-gemini-skill vào ~/.claude/skills/xoa-logo-gemini, rồi kiểm tra và cài giúp mình Python, numpy, opencv-python, ffmpeg nếu máy chưa có.
```

Hoặc tự gõ lệnh:

```
git clone https://github.com/Annie-246/xoa-logo-gemini-skill ~/.claude/skills/xoa-logo-gemini
pip install numpy opencv-python
```

Video cần thêm [ffmpeg](https://ffmpeg.org/download.html). Cài xong thì mở lại Claude Code.

## Cách dùng
Nói với Claude Code như bình thường:

- "Xóa logo Gemini trong ảnh D:/anh/banner.png"
- "Xóa logo Gemini cho tất cả video trong thư mục này"

File gốc được giữ nguyên, bản sạch là file mới. Mỗi lần chạy có kèm một ảnh `.qa.jpg` để bạn so trước và sau.

## Vì sao không bị vết mờ
Logo Gemini là lớp trắng bán trong suốt. Skill tính ngược từng pixel để lấy lại màu bên dưới, nên vân vải hay vân gỗ vẫn còn, khác với cách làm mờ cả ô vuông.

## Lưu ý
- Dùng file gốc tải về, chưa cắt hay resize.
- Đã thử trên ảnh 2720×1530 và video 720×1280 từ Google Flow. Cỡ khác được tính theo tỷ lệ, nếu lệch Claude sẽ đo lại vị trí.
- Skill chỉ xóa logo nhìn thấy. Dấu ẩn SynthID vẫn còn trong file, và bạn vẫn nên gắn nhãn nội dung AI khi nền tảng yêu cầu.
- Chỉ dùng cho ảnh và video của chính bạn.
