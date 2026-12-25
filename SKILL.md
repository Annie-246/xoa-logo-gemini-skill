---
name: xoa-logo-gemini
description: Xóa logo ngôi sao Gemini nhìn thấy ở góc phải dưới của ảnh và video do chính người dùng tạo bằng Gemini, Google Flow, Nano Banana, Veo, Omni. Khôi phục từng pixel thay vì làm mờ, giữ nguyên âm thanh, độ phân giải và file gốc. Dùng khi người dùng nói "xóa logo Gemini", "xóa dấu sao Gemini", "bỏ watermark Gemini", "làm sạch ảnh/video Flow".
---

# Xóa logo Gemini trên ảnh và video

Logo Gemini là một ngôi sao trắng bán trong suốt đè lên hình. Biết độ trong suốt từng pixel thì tính ngược ra được màu gốc, nên vùng logo giữ được vân vải, vân gỗ và ánh sáng thật.

## Phạm vi
- Chỉ xử lý ngôi sao Gemini nhìn thấy, trên ảnh/video người dùng tự tạo. Không dùng cho logo hay watermark của bên khác.
- Không đụng tới dấu ẩn SynthID và nhãn AI. Nếu người dùng hỏi, nói rõ là file vẫn nhận diện được là do AI tạo.
- Luôn làm trên file gốc tải về, trước khi cắt, resize, ghép hay thêm chữ. Không ghi đè file gốc.

## Chuẩn bị (một lần)
Cần Python 3.10+, `pip install numpy opencv-python`. Video cần thêm `ffmpeg` và `ffprobe` trong PATH. Thiếu gì thì hỏi người dùng rồi cài.

## Ảnh
Đường dẫn script tính từ thư mục skill này.

```
python scripts/clean_image.py anh1.png anh2.png --out sach
```

- Xuất `<tên>-clean.png` và `<tên>-clean.qa.jpg` (trái là gốc, phải là kết quả).
- `NOT FOUND`: không thấy ngôi sao, ảnh không bị sửa. Mở ảnh xem. Nếu có logo thật thì đo tâm và bề rộng rồi thêm `--center X Y --width W`.

## Video
```
python scripts/clean_video.py goc.mp4 sach.mp4
```

- Xuất video và `sach.qa.jpg` (trên là gốc, dưới là kết quả, 6 khung rải đều). Âm thanh được chép nguyên.
- Mặc định tâm logo cách mép phải và mép dưới 1/6 cạnh ngắn, rộng 1/15 cạnh ngắn (clip 720×1280 là tâm 600,1160, rộng 48). Lệch thì đo trên khung gốc rồi truyền `--center X Y --width W`.
- `Weak evidence`: kiểm tra lại vị trí. Chỉ thêm `--confirmed` khi đã nhìn thấy đúng logo trên nền sáng, ít tương phản.
- Nếu ảnh đầu vào của video đã dính logo sẵn, sẽ có ngôi sao thứ hai trôi theo cảnh. Cách tốt nhất là xóa logo trên ảnh trước rồi tạo lại video. Không tạo lại được thì chạy từ bản gốc với `--texture DX DY` để mượn vân ở vùng bên cạnh, thêm `--fixed-second` nếu ngôi sao đó đứng yên.

## Kiểm tra trước khi giao
Mở file `.qa.jpg` và nhìn vùng logo: viền sáng, bóng ngôi sao, vân bị nhòe. Với video, phát thử đoạn có máy lia. Còn vết thì nói rõ cho người dùng, không báo là đã sạch.
