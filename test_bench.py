"""
Тестовий стенд перевірки моделі мережевих інтерфейсів (Варіант 4).
Верифікує інкапсуляцію, валідацію властивостей, протокол послідовностей,
агрегацію каналів LACP (__add__) та поліморфне сортування (__lt__).
"""

import time
from hardware_entities import FiberInterface, NetworkInterface


def execute_verification_suite() -> None:
    """Запускає серію функціональних перевірок об'єктно-орієнтованої моделі."""
    border = "#" * 92
    divider = "." * 92

    print(border)
    print(f"{'ПЕРЕВІРКА МОДЕЛІ МЕРЕЖЕВИХ ІНТЕРФЕЙСІВ ТА ОПЕРАТОРІВ LACP':^92}")
    print(border)

    # Ініціалізація тестових об'єктів
    nic_primary = NetworkInterface(
        mac_address="00:1A:2B:3C:4D:01",
        mtu=1500,
        speed_mbps=1000.0,
        frame_buffer=[64, 512, 1280, 1500],
    )
    nic_backup = NetworkInterface(
        mac_address="00:1a:2b:3c:4d:02",
        mtu=1500,
        speed_mbps=100.0,
        frame_buffer=[128, 256, 512],
    )
    sfp_uplink = FiberInterface(
        mac_address="00:1A:2B:AA:BB:10",
        mtu=9000,
        speed_mbps=10000.0,
        wavelength_nm=1310.0,
        frame_buffer=[1500, 4096, 8192],
    )

    # [Етап 1] Форматований і технічний вивід
    print("\n[Етап 1] Представлення об'єктів (__str__ та __repr__):")
    print(f"  * nic_primary : {nic_primary}")
    print(f"  * nic_backup  : {nic_backup}")
    print(f"  * sfp_uplink  : {sfp_uplink}")
    print(f"  * repr(sfp)   : {repr(sfp_uplink)}")
    print(divider)

    # [Етап 2] Інкапсуляція та контроль інваріантів
    print("\n[Етап 2] Валідація через @property та @setter:")
    print(f"  Поточний MTU nic_primary: {nic_primary.mtu} Б")
    nic_primary.mtu = 2000
    print(f"  Оновлений MTU nic_primary: {nic_primary.mtu} Б")

    for test_label, action in [
        ("неприпустимий MTU = 40", lambda: setattr(nic_primary, "mtu", 40)),
        ("некоректний MAC", lambda: setattr(nic_primary, "mac_address", "INVALID-MAC")),
        ("хвиля 500 нм", lambda: setattr(sfp_uplink, "wavelength_nm", 500.0)),
    ]:
        try:
            action()
        except ValueError as exc:
            print(f"  [OK: перехоплено ({test_label})] -> {exc}")

    sfp_uplink.enqueue_frame(2048)
    print(f"  Додано кадр 2048 Б у sfp_uplink; трафік: {sfp_uplink.total_traffic_bytes} Б")
    print(divider)

    # [Етап 3] Послідовність кадрів
    print("\n[Етап 3] Робота протоколу послідовностей (__len__, __getitem__):")
    print(f"  Довжина черги nic_primary : {len(nic_primary)} кадрів")
    print(f"  Перший кадр [0]           : {nic_primary[0]} Б")
    print(f"  Останній кадр [-1]        : {nic_primary[-1]} Б")
    print(f"  Зріз черги [1:3]          : {nic_primary[1:3]}")
    print(divider)

    # [Етап 4] Агрегація каналів (LACP) через '+'
    print("\n[Етап 4] Агрегація каналів LACP через оператор + (__add__):")
    lacp_trunk = nic_primary + nic_backup
    print(f"  Агрегований канал : {lacp_trunk}")
    print(f"  Вміст черги LACP  : {lacp_trunk.frame_buffer}")

    try:
        _ = nic_primary + 1000  # Перевірка реакції на непідтримуваний тип
    except TypeError as exc:
        print(f"  [OK: захист типів __add__] -> {exc}")
    print(divider)

    # [Етап 5] Порівняння та поліморфне сортування
    print("\n[Етап 5] Порівняння інтерфейсів (__eq__, __lt__) і sorted():")
    print(f"  nic_primary == nic_backup : {nic_primary == nic_backup}")
    print(f"  nic_backup < nic_primary  : {nic_backup < nic_primary}")
    print(f"  sfp_uplink < lacp_trunk   : {sfp_uplink < lacp_trunk}")

    port_pool = [sfp_uplink, nic_primary, nic_backup, lacp_trunk]
    print("\n  Ранжування портів за зростанням бітової швидкості:")
    for position, iface in enumerate(sorted(port_pool), start=1):
        print(f"    {position}. {iface}")
    print(border)


def main() -> None:
    t0 = time.perf_counter()
    execute_verification_suite()
    duration_ms = (time.perf_counter() - t0) * 1000.0
    print(f"\nЧас виконання тестів: {duration_ms:.3f} мс")


if __name__ == "__main__":
    main()