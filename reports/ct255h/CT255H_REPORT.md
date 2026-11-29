# SalesPulse CT255H — kết quả nâng cấp và thực nghiệm

Đã áp dụng gói Model Comparison trên baseline `ce511c687fb8fe91604ccc8088e0fb71a32ebcf5`, branch `enhancement/ct255h-model-comparison`. Bộ so sánh gồm baseline, Linear Regression, Random Forest, Decision Tree Regression và SVR.

## Dữ liệu và thiết kế thực nghiệm

Dùng `train.csv` Rossmann thực tế có 1.017.209 dòng và 1.115 cửa hàng. SHA-256 của file là `f6e4597c142d7d909a13d53b68a8e85c00b9a4c7b5ff40adbb37d6829cc1f4cc`.

Cửa hàng 1 và horizon 42 ngày được chọn trước khi xem kết quả, theo cấu hình trong gói bàn giao. Lịch sử có 942 ngày, từ 01/01/2013 đến 31/07/2015.

- Huấn luyện trước validation dùng dữ liệu đến 08/05/2015, tạo 830 mẫu sau độ trễ 28 ngày.
- Validation từ 09/05/2015 đến 19/06/2015 dùng để chọn mô hình theo RMSPE.
- Test độc lập từ 20/06/2015 đến 31/07/2015 được giữ riêng. Mỗi mô hình huấn luyện lại trên lịch sử đến 19/06/2015 trước khi dự báo test.
- Dự báo nhiều bước dùng kết quả bước trước. Chuẩn hóa của SVR được fit riêng trên dữ liệu huấn luyện của từng lượt.

## Kết quả benchmark

Các cột RMSPE và WAPE có đơn vị phần trăm. MAE và RMSE dùng đơn vị Sales của dataset.

| Phương pháp | RMSPE validation | RMSPE test | WAPE test | MAE test | RMSE test |
|---|---:|---:|---:|---:|---:|
| Decision Tree Regression | 10,8030 | 11,2063 | 8,2495 | 310,5689 | 432,5700 |
| Linear Regression | 14,8159 | 10,7598 | 8,6373 | 325,1705 | 420,1537 |
| Random Forest | 17,7776 | 15,6384 | 12,9012 | 485,6942 | 621,2363 |
| SVR | 18,7811 | 12,2620 | 10,5077 | 395,5853 | 505,4944 |
| Seasonal baseline | 23,0925 | 19,1817 | 15,4429 | 581,3810 | 725,8352 |

Decision Tree Regression được chọn theo validation. Lựa chọn này được giữ nguyên khi đọc test, dù Linear Regression đạt RMSPE test thấp hơn.

Kết quả đầy đủ nằm trong [rossmann_benchmark.json](rossmann_benchmark.json). File [rossmann_evaluation_predictions.csv](rossmann_evaluation_predictions.csv) lưu 420 dòng dự báo và giá trị thực tế của 5 phương pháp trên hai cửa sổ. Phép tính riêng từ các dự báo này khớp cả 40 chỉ số JSON với sai số tương đối tối đa 1e-12. Chi tiết nằm trong [benchmark_audit.json](benchmark_audit.json).

## Kiểm chứng ứng dụng

Môi trường đã chạy gồm Windows, Python 3.11.9, Streamlit 1.67.0, scikit-learn 1.8.0 và NumPy 1.26.4. Môi trường ảo dùng `--system-site-packages`, kế thừa các thư viện ML đã có và cài Streamlit đáp ứng `requirements.txt` trong môi trường ảo. pip có cảnh báo xung đột protobuf với các gói toàn máy MediaPipe/VSLR được kế thừa.

Lệnh `python -m unittest discover -s tests -v` đạt 12/12 test. Bao gồm 5 test module dùng chung, 6 test pipeline và 1 test biểu đồ với cả hai luồng. Đã kiểm tra chặn rò rỉ nhãn holdout, trường hợp doanh thu bằng 0, thiếu bản ghi và fallback khi thiếu mô hình tùy chọn. `compileall` và `git diff --check` đều đạt.

Kiểm tra bằng Microsoft Edge headless qua Playwright đã thực hiện các thao tác tải file và điều khiển giao diện thật.

- Rossmann dùng toàn bộ `train.csv` và `store.csv`, mở đủ 7 trang, kiểm tra bảng 5 phương pháp, chọn từng phương pháp và tải CSV có đúng 42 dòng dự báo hữu hạn.
- Giao diện tự chọn Linear Regression trên holdout cuối của toàn bộ lịch sử. Cửa sổ này khác validation của benchmark offline.
- Cửa hàng 13 có khoảng trống lịch sử được huấn luyện trên 212 ngày liên tục từ 01/01/2015. Trang phương pháp hiển thị đúng phạm vi đó.
- Luồng dữ liệu chung dùng 942 dòng Date/Sales thực tế của cửa hàng 1, mở đủ 6 trang, so sánh đủ 5 phương pháp và chuyển từng mô hình với dự báo 3 tháng.
- Ảnh biểu đồ của cả hai luồng được trình duyệt giải mã thành công và có kích thước hiển thị thực tế. Chi tiết thao tác nằm trong [ui_qa.json](ui_qa.json) và [generic_ui_qa.json](generic_ui_qa.json).

## Sửa lỗi trong phạm vi nâng cấp

Hai biểu đồ đường trước đây nhúng SVG trực tiếp bị bộ lọc HTML của Streamlit loại bỏ. Đã chuyển SVG sinh bởi ứng dụng thành ảnh data URI, giữ các đường, màu, nhãn và bố cục. Test hồi quy được quan sát thất bại trước sửa và đạt sau sửa.

Đã sửa mô tả trang phương pháp từ toàn bộ chuỗi thành đoạn liên tục gần nhất, đồng thời cập nhật README cho bộ 5 phương pháp, phụ thuộc tùy chọn và số kỳ tối thiểu.

Graphify đã làm mới đồ thị AST sau thay đổi, đạt 185 nút và 499 cạnh. Kiểm tra tác động xác nhận hai hàm biểu đồ tiếp tục được dùng bởi các trang Tổng quan, Xu hướng, Cửa hàng và Dự báo.

## Phạm vi diễn giải

Benchmark đo một cửa hàng với một horizon. Lịch mở cửa, promo và ngày lễ của kỳ test được giả định biết trước. Unit test sử dụng fixture tạo sẵn, còn benchmark và kiểm tra giao diện sử dụng dữ liệu Rossmann thật.

Phiên kiểm tra giao diện dùng train/store, dự báo tương lai theo lịch mở cửa suy ra và promo/ngày lễ mặc định. Các CSV tương lai là dự báo từ mô hình. Dữ liệu quan sát kết thúc ngày 31/07/2015 nên chưa đánh giá sai số cho khoảng tương lai đó.
