"""Test cơ bản. Chạy: pytest -q"""
import statistics
import pytest
from sw_sim import simulate, theory


# ---------- Kiểm tra tham số đầu vào ----------
@pytest.mark.parametrize("bad", [
    dict(n_packets=0),
    dict(n_packets=-5),
    dict(p_data=-0.1),
    dict(p_data=1.5),
    dict(p_ack=-0.1),
    dict(p_ack=1.2),
    dict(p_data=1),          # gói không bao giờ tới nơi -> không dừng được
    dict(p_ack=1),
    dict(t_trans=0),
    dict(t_trans=-0.01),
    dict(t_prop=-0.01),
    dict(timeout=0.05),      # nhỏ hơn t_trans + 2*t_prop = 0.11
    dict(timeout=0.11),      # bằng đúng: vẫn không hợp lệ
])
def test_invalid_params_rejected(bad):
    with pytest.raises(ValueError):
        simulate(**bad)


def test_zero_propagation_delay_is_valid():
    r = simulate(n_packets=5, p_data=0, p_ack=0, t_trans=0.01, t_prop=0, timeout=0.05, seed=1)
    assert r["total_time"] == pytest.approx(5 * 0.01)


# ---------- Đúng đắn của giao thức ----------
def test_no_loss():
    # Kênh lý tưởng: không gửi lại, thời gian = n * (t_trans + RTT)
    r = simulate(n_packets=10, p_data=0, p_ack=0, t_trans=0.01, t_prop=0.05, timeout=0.2, seed=1)
    assert r["retransmissions"] == 0
    assert r["total_time"] == pytest.approx(10 * (0.01 + 0.1))


def test_delivery_exactly_once_in_order():
    # Dù mất nhiều, mỗi gói vẫn được chuyển lên đúng 1 lần và đúng thứ tự
    r = simulate(n_packets=50, p_data=0.4, p_ack=0.4, seed=7)
    assert r["delivered"] == list(range(50))


def test_duplicates_come_from_lost_acks():
    # Nếu chỉ mất gói dữ liệu (không mất ACK) thì bên nhận không bao giờ thấy gói trùng
    r = simulate(n_packets=50, p_data=0.4, p_ack=0, seed=3)
    assert r["duplicates"] == 0
    assert r["delivered"] == list(range(50))


def test_lost_ack_causes_duplicates():
    # Chỉ mất ACK: mỗi lần mất ACK thì lần gửi lại chắc chắn là gói TRÙNG
    r = simulate(n_packets=50, p_data=0, p_ack=0.4, seed=3)
    assert r["duplicates"] == r["ack_lost"] > 0
    assert r["delivered"] == list(range(50))


def test_same_seed_same_result():
    a = simulate(n_packets=30, p_data=0.2, p_ack=0.2, seed=42)
    b = simulate(n_packets=30, p_data=0.2, p_ack=0.2, seed=42)
    assert a["total_time"] == b["total_time"]


def test_simulation_matches_theory():
    runs = [simulate(n_packets=200, p_data=0.2, p_ack=0.2, seed=s)["attempts_per_packet"]
            for s in range(100)]
    assert statistics.mean(runs) == pytest.approx(theory(0.2, 0.2)["attempts_per_packet"], rel=0.03)


# ---------- Hai kịch bản xác định dùng trong báo cáo ----------
def test_scenario_data_lost():
    # DATA(0) mất -> timeout -> gửi lại -> ACK(0) -> DATA(1)
    r = simulate(n_packets=2, forced={0: "data"}, t_trans=0.01, t_prop=0.05, timeout=0.2)
    assert r["data_sent"] == 3 and r["retransmissions"] == 1
    assert r["data_lost"] == 1 and r["duplicates"] == 0
    assert r["total_time"] == pytest.approx(0.2 + 2 * 0.11)


def test_scenario_ack_lost():
    # DATA(0) tới nơi, ACK(0) mất -> timeout -> gửi lại -> bên nhận thấy TRÙNG
    r = simulate(n_packets=2, forced={0: "ack"}, t_trans=0.01, t_prop=0.05, timeout=0.2)
    assert r["ack_lost"] == 1 and r["duplicates"] == 1
    assert r["delivered"] == [0, 1]          # tầng trên vẫn chỉ nhận mỗi gói 1 lần
    assert r["total_time"] == pytest.approx(0.2 + 2 * 0.11)


# ---------- Thống kê bổ sung ----------
def test_extra_stats_consistent():
    r = simulate(n_packets=40, p_data=0.2, p_ack=0.2, seed=5)
    assert r["avg_time_per_packet"] == pytest.approx(r["total_time"] / 40)
    assert r["attempts_per_packet"] == pytest.approx(r["data_sent"] / 40)
    assert r["retransmission_rate"] == pytest.approx(100 * r["retransmissions"] / r["data_sent"])
    assert r["data_sent"] == 40 + r["retransmissions"]


def test_theory_duplicates_formula():
    assert theory(0.4, 0)["duplicates_per_packet"] == pytest.approx(0)
    assert theory(0, 0.5)["duplicates_per_packet"] == pytest.approx(1.0)
