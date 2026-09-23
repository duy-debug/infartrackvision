# Structural-Edge-Monitor

Ứng dụng desktop phục vụ thu thập dữ liệu hình ảnh và theo dõi chuyển vị mục tiêu trên kết cấu bằng camera. Phiên bản hiện tại tập trung vào luồng làm việc thực tế với:

- camera RTSP, đặc biệt là `IMOU`
- chọn ROI thủ công hoặc nhận diện `QR`
- theo dõi chuyển vị `DX`, `DY` với nội suy dưới pixel
- hiển thị bảng dữ liệu, đồ thị và xuất Excel

README này mô tả đúng trạng thái hiện tại của mã nguồn và ưu tiên kịch bản sử dụng `IMOU kết nối LAN trực tiếp với máy tính`, không dùng Wi-Fi.

## 1. Mục tiêu dự án

Mục tiêu của dự án là xây dựng một công cụ giám sát hỗ trợ:

- nhận luồng ảnh thời gian thực từ camera
- xác định các vùng mục tiêu cần theo dõi
- theo dõi dịch chuyển tương đối của từng mục tiêu theo thời gian
- hỗ trợ hậu xử lý dữ liệu phục vụ đánh giá rung động và chuyển vị kết cấu

Ở trạng thái hiện tại, giao diện người dùng đã hỗ trợ tốt bài toán `tracking chuyển vị`. Một quy trình AI hoàn chỉnh cho `phân loại hư hỏng` chưa được lộ diện thành một luồng end-user riêng trong GUI.

## 2. Chức năng hiện có

- Kết nối nguồn ảnh từ:
  - `RTSP`
  - `Basler`
  - `Video file`
- Chế độ hiển thị:
  - `single camera`
  - `dual cameras`
- Xác định mục tiêu:
  - chọn ROI thủ công
  - tự động phát hiện `QR code`
- Theo dõi chuyển vị nhiều mục tiêu đồng thời
- Tùy chọn nội suy dưới pixel:
  - `No Interpolation`
  - `Quadratic Interpolation`
  - `Gaussian kernel`
- Xem bảng dữ liệu tracking
- Hiển thị đồ thị và FDD
- Xuất và nhập dữ liệu Excel

## 3. Phạm vi sử dụng khuyến nghị

Nếu chỉ dùng camera `IMOU`, quy trình khuyến nghị là:

- không dùng `Basler`
- không dùng `Advanced Settings`
- kết nối camera qua `RTSP`
- chọn mục tiêu trên khung hình chính
- chạy tracking và xuất dữ liệu

## 4. Kiến trúc thư mục

```text
config/                  Lưu cấu hình runtime, ví dụ RTSP URL
gui/                     Giao diện chính, dialog, controller
plots/                   Bảng dữ liệu và cửa sổ đồ thị
roi/                     Chọn ROI, QR detector, xử lý ROI
sources/                 Quản lý nguồn Basler, RTSP, video
tracking/                Logic tracking và nội suy dưới pixel
utils/                   Thành phần dùng chung
tests/                   Test modules
main.py                  Điểm khởi động ứng dụng
requirements.txt         Danh sách thư viện Python
build.bat                Script build executable bằng PyInstaller
```

## 5. Yêu cầu hệ thống

- Windows
- Python `3.10+` khuyến nghị
- Camera hoặc video mẫu để kiểm thử
- Với Basler: cần cài `Pylon runtime`

Đối với kịch bản `IMOU`, không cần Basler và không cần Pylon để chạy luồng RTSP.

## 6. Cài đặt môi trường

Thoát khỏi bất kỳ môi trường ảo:
```powershell
deactivate
```

Tạo môi trường ảo:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Cài thư viện:

```powershell
pip install -r requirements.txt
```

## 7. Chạy ứng dụng

### 7.1 Trên máy tính Windows/Linux thông thường

```powershell
python main.py
```

### 7.2 Trên Jetson Nano / Jetson Orin NX (ARM)

**Lưu ý quan trọng:** Jetson device có tài nguyên hạn chế. Cần tối ưu bằng cách giới hạn số nhân CPU.

#### 7.2.1 Xem thông tin CPU Jetson

```bash
# Kiểm tra số nhân có sẵn
nproc

# Xem chi tiết
cat /proc/cpuinfo
```

**Ví dụ:**
- Jetson Nano: 4 nhân
- Jetson Orin NX: 8 nhân

#### 7.2.2 Chạy với số nhân cụ thể

**Cách 1: Chạy với toàn bộ nhân hiện có**
```bash
python main.py
```

**Cách 2: Giới hạn số nhân (Khuyến nghị cho Jetson Nano)**
```bash
# Chạy với 2 nhân (tiết kiệm tài nguyên)
taskset -c 0-1 python main.py

# Chạy với 3 nhân
taskset -c 0-2 python main.py

# Chạy với 6 nhân (toàn bộ)
taskset -c 0-5 python main.py
```

**Cách 3: Giới hạn trong Python script**
```bash
export OPENBLAS_NUM_THREADS=2
export MKL_NUM_THREADS=2
export OMP_NUM_THREADS=2
python main.py
```

#### 7.2.3 Tối ưu hiệu suất Jetson

**Bật Maximum Performance Mode:**
```bash
# Jetson Nano
sudo nvpmodel -m 0  # (0=Max Perf, 1=15W power mode)
sudo jetson_clocks

# Jetson Orin NX
sudo nvpmodel -m 0
sudo nvpmodel -m 2  # Hoặc 2=Max
sudo /usr/bin/jetson_clocks
```

**Kiểm tra trạng thái:**
```bash
sudo tegrastats
```

#### 7.2.4 Chạy nền (Background) trên Jetson

```bash
# Chạy nền với output log
nohup taskset -c 0-3 python main.py > app.log 2>&1 &

# Xem process
ps aux | grep python

# Xem log real-time
tail -f app.log

# Kill process (nếu cần)
pkill -f "python main.py"
```

#### 7.2.5 Chạy với tối ưu GPU (nếu sử dụng Basler hoặc CUDA)

```bash
# Bật CUDA acceleration (Orin NX hỗ trợ)
export CUDA_VISIBLE_DEVICES=0
python main.py

# Hoặc giới hạn GPU memory
export CUDA_VISIBLE_DEVICES=0
export TF_GPU_THREAD_MODE=gpu_private
python main.py
```

---

**Khuyến nghị cho từng device:**

| Device | Số nhân | Lệnh chạy |
|--------|--------|----------|
| **Jetson Nano** | 4 | `taskset -c 0-2 python main.py` (2-3 nhân) |
| **Jetson Orin NX** | 8 | `taskset -c 0-7 python main.py` (toàn bộ) |
| **PC Windows** | 8+ | `python main.py` |



## 8. Quy trình sử dụng với IMOU qua LAN trực tiếp

Phần này là luồng sử dụng thực tế phù hợp nhất với yêu cầu hiện tại.

### 8.1. Sơ đồ kết nối

```text
Máy tính <-> dây LAN <-> camera IMOU
```

Lưu ý:

- Không cần Wi-Fi.
- Không cần Internet.
- Camera vẫn phải có nguồn riêng hoặc cấp nguồn PoE phù hợp.
- Máy tính và camera vẫn phải cùng lớp mạng IP.

Ví dụ:

- PC: `192.168.1.65`
- Camera: `192.168.1.108`
- Subnet mask: `255.255.255.0`

### 8.2. Kiểm tra kết nối trước khi mở app

Nên kiểm tra theo thứ tự:

1. Cổng LAN có sáng đèn link.
2. Camera đã được cấp nguồn.
3. Máy tính đã đặt IP tĩnh cùng lớp mạng với camera.
4. Ping được camera:

```powershell
ping 192.168.1.108
```

5. Nếu có VLC, nên kiểm tra RTSP trước:

```text
rtsp://admin:PASSWORD@192.168.1.65:554/cam/realmonitor?channel=1&subtype=0
```

Nếu stream chính nặng hoặc giật, dùng:

```text
rtsp://admin:PASSWORD@192.168.1.65:554/cam/realmonitor?channel=1&subtype=1
```

### 8.3. Kết nối IMOU trong app

1. Mở app.
2. Ở `Source`, chọn `Advance connect`.
3. Trong hộp thoại:
   - nhập trực tiếp `RTSP URL`
   - hoặc dùng `IMOU Quick Builder`
4. Tại `Connection Mode`, chọn `Single camera / main view`.
5. Bấm `Connect`.

Nếu kết nối thành công, khung hình chính sẽ hiển thị luồng IMOU.

## 9. Quy trình tracking chuẩn

Sau khi hình camera đã hiển thị, thực hiện theo đúng thứ tự sau:

1. Kết nối camera IMOU qua `Advance connect`.
2. Vào menu `Identify Target`.
3. Chọn `Identify Target Basler`.

Lưu ý:
Trong chế độ `single view RTSP`, menu này đang điều khiển `khung hình chính`. Tên menu còn giữ từ luồng Basler cũ, nhưng vẫn là cách dùng đúng với RTSP main view.

4. Chọn mục tiêu:
   - kéo chuột để tạo ROI thủ công
   - hoặc bấm `Auto Detect QR`
5. Bấm `Save Target`.
6. Bấm `Continuous Display` để quay lại live view.
7. Chọn `Subpixel method`.
   - Khuyến nghị bắt đầu bằng `Quadratic Interpolation`
8. Bấm `Start Tracking`.
9. Khi cần dừng, bấm `Stop Tracking`.
10. Xem kết quả tại cửa sổ `Targets Displacement`.

## 10. Xem và xuất dữ liệu

Sau khi dừng tracking, app mở cửa sổ `Targets Displacement`.

### 10.1. Các tab chính

- `Data Tracking`: chuỗi thời gian với `DX`, `DY`
- `ROIs List`: danh sách ROI đã lưu

### 10.2. Các thao tác hỗ trợ

- `Show Plots`: hiển thị đồ thị chuyển vị
- `Show FDD Plots`: phân tích FDD nếu đủ số mẫu
- `File -> Export Data`: xuất Excel
- `File -> Import Data`: nạp lại dữ liệu đã lưu

## 11. Cách build file chạy

Repo có sẵn script build:

```powershell
build.bat
```

Script này dùng `PyInstaller` để đóng gói ứng dụng desktop.

## 12. Giới hạn hiện tại

README này ghi rõ để tránh hiểu nhầm về trạng thái dự án:

- `Advanced Settings` dành cho Basler, không phải luồng chính cho IMOU.
- ROI phải được `Save Target` trước khi tracking.
- Khi đang ở chế độ chọn target, cần quay lại `Continuous Display` trước khi bấm `Start Tracking`.
- `Show Affine Plots` và `Show Plots Test` hiện chưa có nghiệp vụ hoàn chỉnh.
- GUI hiện hỗ trợ rõ ràng bài toán `tracking chuyển vị`; một luồng AI riêng cho `nhận diện hư hỏng` chưa được hoàn thiện thành chức năng vận hành độc lập trong giao diện.

## 13. Khắc phục sự cố

### 13.1. Không lên hình từ IMOU

- Kiểm tra camera có nguồn.
- Kiểm tra PC và camera cùng lớp mạng.
- Ping camera trước khi mở app.
- Kiểm tra RTSP bằng VLC trước khi thử trong app.

### 13.2. Không phát hiện được QR

- Phải đưa khung hình vào `Identify Target` mode trước.
- Sau đó mới bấm `Auto Detect QR`.
- Đảm bảo QR đủ lớn, đủ sáng và nằm trọn trong ảnh.

### 13.3. Tracking chạy nhưng dữ liệu không hữu ích

- Kiểm tra đã `Save Target` chưa.
- Kiểm tra đã bấm `Continuous Display` để trở về live view chưa.
- Thử lại với `Quadratic Interpolation`.

### 13.4. Không ping được camera khi nối LAN trực tiếp

- Kiểm tra IP máy tính đã đặt tĩnh chưa.
- Kiểm tra IP camera có cùng lớp mạng không.
- Kiểm tra camera có đang ở chế độ `DHCP` không.
- Nếu camera đang để DHCP mà nối thẳng không qua router, cần cấu hình lại camera sang IP tĩnh.

## 14. Hướng phát triển đề xuất

- Chuẩn hóa tên menu `Identify Target Basler` để phản ánh đúng `main view`
- Bổ sung tài liệu vận hành song ngữ
- Tách rõ luồng `tracking chuyển vị` và `nhận diện hư hỏng`
- Bổ sung chuyển đổi đơn vị từ `pixel` sang `mm`
- Hoàn thiện phần `Affine plots`
- Bổ sung test tự động cho các luồng RTSP và ROI processing

## 15. License

Hiện tại repo chưa có file license. Cần bổ sung trước khi công khai hoặc phân phối chính thức.