# Cơ sở lý thuyết: Stop-and-Wait ARQ

## 1. Nguyên lý

Bên gửi gửi một gói rồi **dừng lại chờ ACK**. Có ba tình huống:

1. Gói tới nơi, ACK về kịp: gửi gói tiếp theo.
2. **Gói dữ liệu bị mất**: bên nhận không biết gì; bên gửi hết timeout và gửi lại.
3. **ACK bị mất**: bên nhận đã nhận gói nhưng bên gửi không biết; hết timeout bên gửi gửi lại,
   bên nhận nhận **gói trùng**.

Số thứ tự 0/1 luân phiên giúp bên nhận phân biệt gói mới với gói trùng ở tình huống 3: nếu seq
trùng với gói vừa nhận thì bỏ đi nhưng vẫn gửi lại ACK. Nếu không có số thứ tự, bên nhận sẽ chuyển
cùng một dữ liệu lên tầng trên hai lần. Chỉ cần 1 bit vì tại mọi thời điểm chỉ có một gói chưa được ACK.

## 2. Sơ đồ hoạt động

Xem `results/timeline_data_lost.png` (gói dữ liệu mất) và `results/timeline_ack_lost.png` (ACK mất).

Kịch bản 1: DATA(0) mất → timeout → gửi lại DATA(0) → bên nhận nhận mới, gửi ACK(0) → bên gửi nhận
ACK(0), gửi DATA(1).

Kịch bản 2: DATA(0) tới nơi, ACK(0) mất → timeout → gửi lại DATA(0) → bên nhận thấy **trùng**, bỏ đi,
gửi lại ACK(0) → bên gửi nhận ACK(0), gửi DATA(1).

## 3. Công thức

Ký hiệu: `p_d` = xác suất mất gói dữ liệu, `p_a` = xác suất mất ACK, `T_f` = `t_trans`,
`T_p` = `t_prop`, `T_o` = timeout.

**Xác suất một lần thử thành công** (cả gói và ACK đều qua):

    p_s = (1 − p_d)(1 − p_a)

**Số lần gửi kỳ vọng mỗi gói.** Các lần thử độc lập nên số lần gửi theo phân phối hình học:

    E[N] = 1 / p_s

**Tỉ lệ gửi lại** (phần trăm số lần gửi là gửi lại):

    (E[N] − 1) / E[N] = 1 − p_s

**Thời gian kỳ vọng mỗi gói.** Mỗi lần thất bại tốn `T_o`, lần thành công cuối cùng tốn
`T_ok = T_f + 2·T_p`:

    E[T] = T_ok + (E[N] − 1)·T_o

**Thông lượng và hiệu suất:**

    S = 1 / E[T]   (gói/giây)
    U = T_f / E[T]

Khi không mất gói, `U = T_f / (T_f + 2·T_p)`: hiệu suất thấp khi trễ lan truyền lớn so với thời gian
đẩy gói lên đường truyền (đây là nhược điểm chính của Stop-and-Wait trên đường dài).

**Số gói trùng kỳ vọng mỗi gói.** Số lần gói tới nơi mỗi gói là `E[N]·(1 − p_d)`; lần tới đầu tiên là
gói mới, các lần còn lại là gói trùng:

    E[D] = E[N]·(1 − p_d) − 1

Hệ quả: nếu `p_a = 0` thì `E[D] = 0`; nếu `p_d = 0` thì `E[D] = 1/(1 − p_a) − 1`.

## 4. Điều rút ra từ thí nghiệm A và B

Trong mô hình này, mất gói dữ liệu và mất ACK có **cùng** `p_s` khi `p_d = p_a`, nên thông lượng và
số lần gửi **giống nhau** (đồ thị trùng nhau). Hai loại mất chỉ khác nhau ở **gói trùng ở bên nhận**:
mất dữ liệu không sinh ra gói trùng, mất ACK thì có. Đây là lý do cần số thứ tự. Nếu mô hình thực tế
hơn (ví dụ ACK nhỏ nên ít bị mất hơn, hoặc timeout phụ thuộc loại mất) thì hai đường mới tách ra.

## 5. So sánh mô phỏng và lý thuyết

Điền sau khi chạy `python experiments.py`: so sánh các cột trong `results/summary.csv`
(số lần gửi, thời gian mỗi gói, tỉ lệ gửi lại, số gói trùng) và nhận xét sai lệch.
