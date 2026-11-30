# Lab Day 16 – Thu thập dữ liệu nâng cao

Bài làm cá nhân của Hoàng Kim Chi (`2A202603172`), đề D: phân tích độ phủ dữ liệu KITTI và phát hiện ảnh gần trùng bằng pHash, so sánh với embedding ResNet18, đề xuất kế hoạch thu thập bổ sung.

- [Báo cáo và hướng dẫn chạy lại](D/README.md)
- [Thông tin bài nộp](D/submission.json)
- [Bằng chứng](D/evidence/)
- [Kết quả](D/results/)
- [Mã nguồn](D/tools/)

Toàn bộ file bài nộp nằm trong `D/`. Dữ liệu gồm 136 ảnh từ 6 drive KITTI; ảnh gốc, ảnh ghép, môi trường Python và trọng số mô hình được giữ ngoài repo. Khi chạy lại, tải dữ liệu theo báo cáo và đặt `$KittiRoot` thành đường dẫn thư mục KITTI trên máy.

Kết quả đã chạy lại: pHash 41 cảnh ước lượng, ResNet18 18 cảnh ước lượng; `scene_basis=estimate`. Nhãn kiểm có trợ lý AI hỗ trợ; bước tự kiểm lại 5 cặp lần hai theo guideline chưa thực hiện, được ghi rõ trong báo cáo.
