"""Mô phỏng giao thức Stop-and-Wait ARQ (rdt 3.0) trên kênh có mất gói.

Mô hình:
- Bên gửi gửi 1 gói (số thứ tự 0/1 luân phiên), rồi chờ ACK.
- Kênh có thể làm mất gói dữ liệu (xác suất p_data) và mất ACK (xác suất p_ack).
- Nếu hết timeout mà chưa có ACK thì bên gửi gửi lại.
- Bên nhận dùng số thứ tự 0/1 để phát hiện gói trùng lặp (do ACK bị mất).

Giả định đơn giản hóa (nhớ nêu trong báo cáo):
- Thời gian truyền ACK bỏ qua (ACK rất nhỏ).
- Chỉ có một gói trong kênh tại một thời điểm nên không cần hàng đợi sự kiện.
- Timer bắt đầu đếm từ lúc bắt đầu gửi gói.
- timeout phải lớn hơn thời gian đi-về, nên không có timeout sớm.
- Mất gói dữ liệu và mất ACK đều làm bên gửi chờ đủ `timeout` (nên hai loại mất
  gây ra cùng chi phí thời gian; khác nhau ở chỗ mất ACK sinh ra gói trùng lặp).
"""
import random


def validate_params(n_packets, p_data, p_ack, t_trans, t_prop, timeout):
    """Kiểm tra tham số đầu vào, báo ValueError với thông báo rõ ràng."""
    if not isinstance(n_packets, int) or n_packets <= 0:
        raise ValueError("n_packets phải là số nguyên > 0")
    if not 0 <= p_data <= 1:
        raise ValueError("p_data phải nằm trong [0, 1]")
    if not 0 <= p_ack <= 1:
        raise ValueError("p_ack phải nằm trong [0, 1]")
    if p_data == 1 or p_ack == 1:
        # xác suất = 1 nghĩa là gói không bao giờ tới nơi -> vòng lặp không dừng
        raise ValueError("p_data và p_ack phải < 1, nếu không gói không bao giờ được gửi xong")
    if t_trans <= 0:
        raise ValueError("t_trans phải > 0")
    if t_prop < 0:
        raise ValueError("t_prop phải >= 0")
    if timeout <= t_trans + 2 * t_prop:
        raise ValueError("timeout phải lớn hơn t_trans + 2*t_prop")


def simulate(n_packets=20, p_data=0.1, p_ack=0.1,
             t_trans=0.01, t_prop=0.05, timeout=0.2,
             seed=None, verbose=False, forced=None):
    """Chạy mô phỏng và trả về dict thống kê.

    n_packets : số gói cần gửi thành công
    p_data    : xác suất mất gói dữ liệu
    p_ack     : xác suất mất ACK
    t_trans   : thời gian đẩy một gói lên đường truyền (giây)
    t_prop    : trễ lan truyền một chiều (giây)
    timeout   : thời gian chờ ACK trước khi gửi lại (giây)
    seed      : hạt giống ngẫu nhiên, để chạy lại cho cùng kết quả
    forced    : (dùng cho kịch bản minh họa) dict {chỉ số lần gửi: "data" | "ack"}
                ép lần gửi thứ k (đếm từ 0) bị mất gói dữ liệu hoặc mất ACK,
                các lần khác không mất. Khi có forced thì không dùng ngẫu nhiên.
    """
    validate_params(n_packets, p_data, p_ack, t_trans, t_prop, timeout)
    rtt = 2 * t_prop

    rng = random.Random(seed)   # bộ sinh số ngẫu nhiên riêng, có seed
    clock = 0.0                 # đồng hồ mô phỏng (giây)
    expected = 0                # số thứ tự bên nhận đang chờ
    delivered = []              # các gói bên nhận chuyển lên tầng trên
    events = []                 # (thời điểm, loại sự kiện, số thứ tự) để vẽ sơ đồ thời gian

    stats = {"data_sent": 0, "data_lost": 0, "ack_lost": 0,
             "retransmissions": 0, "duplicates": 0}

    def log(msg, dt=0.0):
        # dt: độ lệch so với đồng hồ hiện tại (dùng cho sự kiện xảy ra giữa chừng)
        if verbose:
            print(f"[t={clock + dt:8.3f}s] {msg}")

    def is_lost(kind, p):
        """Gói (kind='data') hoặc ACK (kind='ack') có bị mất lần gửi này không?"""
        if forced is not None:
            return forced.get(stats["data_sent"] - 1) == kind
        return rng.random() < p

    for i in range(n_packets):
        seq = i % 2             # số thứ tự 0/1 luân phiên
        first_try = True

        while True:             # lặp đến khi gói i được ACK
            stats["data_sent"] += 1
            if not first_try:
                stats["retransmissions"] += 1
            t0 = clock          # thời điểm bắt đầu lần gửi này
            log(f"Gửi gói #{i} (seq={seq})" + ("" if first_try else "  <-- gửi lại"))
            events.append((t0, "send", seq))
            first_try = False

            # 1) Gói dữ liệu có bị mất không?
            if is_lost("data", p_data):
                stats["data_lost"] += 1
                clock += timeout
                log(f"  Gói dữ liệu bị MẤT -> hết timeout")
                events.append((t0 + (t_trans + t_prop) / 2, "data_lost", seq))
                events.append((clock, "timeout", seq))
                continue

            # 2) Gói tới bên nhận
            t_rx = t0 + t_trans + t_prop
            if seq == expected:
                delivered.append(i)
                expected = 1 - expected
                log(f"  Bên nhận: gói mới seq={seq}, chuyển lên tầng trên", t_trans + t_prop)
                events.append((t_rx, "recv_new", seq))
            else:
                stats["duplicates"] += 1
                log(f"  Bên nhận: gói TRÙNG seq={seq}, bỏ đi, vẫn gửi lại ACK", t_trans + t_prop)
                events.append((t_rx, "recv_dup", seq))

            # 3) ACK có bị mất không?
            if is_lost("ack", p_ack):
                stats["ack_lost"] += 1
                clock += timeout
                log(f"  ACK{seq} bị MẤT -> hết timeout")
                events.append((t_rx + t_prop / 2, "ack_lost", seq))
                events.append((clock, "timeout", seq))
                continue

            # 4) ACK về tới bên gửi
            clock += t_trans + rtt
            log(f"  Nhận ACK{seq}, gói #{i} xong")   # đồng hồ đã cộng đủ 1 vòng đi-về
            events.append((clock, "ack_ok", seq))
            break

    stats.update({
        "n_packets": n_packets,
        "total_time": clock,
        "delivered": delivered,
        "events": events,
        "throughput": n_packets / clock,                # gói/giây
        "efficiency": n_packets * t_trans / clock,      # tỉ lệ thời gian đang đẩy dữ liệu có ích
        "attempts_per_packet": stats["data_sent"] / n_packets,   # số lần gửi trung bình mỗi gói
        "avg_time_per_packet": clock / n_packets,        # thời gian TB để gửi thành công 1 gói
        "retransmission_rate": 100 * stats["retransmissions"] / stats["data_sent"],  # % lần gửi là gửi lại
    })
    return stats


def theory(p_data, p_ack, t_trans=0.01, t_prop=0.05, timeout=0.2):
    """Giá trị kỳ vọng theo lý thuyết để so với mô phỏng.

    Xác suất một lần thử thành công: ps = (1 - p_data) * (1 - p_ack)
    Số lần gửi kỳ vọng mỗi gói:     1 / ps  (phân phối hình học)
    Thời gian kỳ vọng mỗi gói:      t_ok + (1/ps - 1) * timeout
    với t_ok = t_trans + 2 * t_prop là thời gian của một lần thử thành công.
    Tỉ lệ gửi lại (% số lần gửi):   (1/ps - 1) / (1/ps) = 1 - ps
    Số gói trùng kỳ vọng mỗi gói:   (1/ps) * (1 - p_data) - 1
                                     (số lần gói tới nơi, trừ đi 1 lần "mới")
    """
    ps = (1 - p_data) * (1 - p_ack)
    attempts = 1 / ps
    t_ok = t_trans + 2 * t_prop
    time_per_packet = t_ok + (attempts - 1) * timeout
    # Mỗi lần thử: gói tới nơi với xác suất (1-p_data), rồi ACK mất với xác suất p_ack.
    # Một gói trùng xuất hiện khi gói tới nơi nhưng bên nhận đã có nó từ lần thử trước,
    # tức là mỗi lần thử gói tới nơi MÀ không phải lần tới nơi đầu tiên.
    # Số lần tới nơi kỳ vọng mỗi gói = (1/ps)*(1-p_data); trừ 1 lần "mới" => số trùng:
    duplicates = attempts * (1 - p_data) - 1
    return {"attempts_per_packet": attempts,
            "time_per_packet": time_per_packet,
            "throughput": 1 / time_per_packet,
            "efficiency": t_trans / time_per_packet,
            "retransmission_rate": 100 * (1 - ps),
            "duplicates_per_packet": duplicates}


if __name__ == "__main__":
    # Chạy thử một kịch bản nhỏ, in log từng bước
    res = simulate(n_packets=6, p_data=0.3, p_ack=0.3, seed=1, verbose=True)
    print()
    print("Gói được chuyển lên tầng trên:", res["delivered"])
    print(f"Tổng thời gian: {res['total_time']:.3f}s, "
          f"số lần gửi: {res['data_sent']}, gửi lại: {res['retransmissions']}")
