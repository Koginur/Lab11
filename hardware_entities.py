"""
Модуль апаратних мережевих інтерфейсів (Варіант 4).
Реалізує базовий клас NetworkInterface та похідний оптичний порт FiberInterface
з інкапсуляцією даних, валідацією через @property та перевантаженням dunder-методів.
"""

import math
import re
from typing import List, Optional, Union


class NetworkInterface:
    """Модель мережевого порту з MAC-адресою, MTU, бітовою швидкістю та чергою кадрів."""

    _MAC_PATTERN = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")
    _MIN_MTU = 68
    _MAX_MTU = 9000

    def __init__(
        self,
        mac_address: str,
        mtu: int,
        speed_mbps: float,
        frame_buffer: Optional[List[int]] = None,
    ) -> None:
        self.__mac_address: str = ""
        self.__mtu: int = self._MIN_MTU
        self.__speed_mbps: float = 0.0
        self.__frame_buffer: List[int] = []

        # Валідація початкових параметрів через відповідні сетери
        self.mac_address = mac_address
        self.mtu = mtu
        self.speed_mbps = speed_mbps

        if frame_buffer is not None:
            for frame_size in frame_buffer:
                self.enqueue_frame(frame_size)

    # --- Властивості (гетери та сетери) ---

    @property
    def mac_address(self) -> str:
        """Повертає фізичну MAC-адресу інтерфейсу."""
        return self.__mac_address

    @mac_address.setter
    def mac_address(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError("MAC-адреса повинна передаватися як рядок.")
        cleaned = value.strip().upper()
        if not self._MAC_PATTERN.fullmatch(cleaned):
            raise ValueError(
                f"Некоректний формат MAC-адреси: '{value}'. "
                "Очікується шаблон XX:XX:XX:XX:XX:XX."
            )
        self.__mac_address = cleaned

    @property
    def mtu(self) -> int:
        """Максимальний розмір корисного блоку даних (MTU) у байтах."""
        return self.__mtu

    @mtu.setter
    def mtu(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError("Значення MTU повинно бути цілим числом.")
        if not (self._MIN_MTU <= value <= self._MAX_MTU):
            raise ValueError(
                f"MTU повинен бути в межах від {self._MIN_MTU} до {self._MAX_MTU} "
                f"байтів (отримано {value})."
            )
        if self.__frame_buffer and value < max(self.__frame_buffer):
            raise ValueError(
                "Неможливо зменшити MTU нижче за розмір найбільшого кадру в черзі."
            )
        self.__mtu = value

    @property
    def speed_mbps(self) -> float:
        """Пропускна здатність каналу в Мбіт/с."""
        return self.__speed_mbps

    @speed_mbps.setter
    def speed_mbps(self, value: Union[int, float]) -> None:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise TypeError("Бітова швидкість має бути числовим значенням.")
        if value <= 0.0:
            raise ValueError("Бітова швидкість каналу повинна бути строго більшою за 0.")
        self.__speed_mbps = float(value)

    @property
    def frame_buffer(self) -> List[int]:
        """Повертає захищену копію буфера розмірів кадрів."""
        return list(self.__frame_buffer)

    @property
    def total_traffic_bytes(self) -> int:
        """Сумарний обсяг даних у черзі інтерфейсу (у байтах)."""
        return sum(self.__frame_buffer)

    # --- Методи роботи з чергою кадрів ---

    def enqueue_frame(self, frame_bytes: int) -> None:
        """Додає Ethernet-кадр до буфера передачі після перевірки ліміту MTU."""
        if not isinstance(frame_bytes, int) or isinstance(frame_bytes, bool):
            raise TypeError("Розмір кадру має бути цілим числом байтів.")
        if frame_bytes <= 0 or frame_bytes > self.__mtu:
            raise ValueError(
                f"Розмір кадру ({frame_bytes} Б) має належати діапазону 1..{self.__mtu} Б."
            )
        self.__frame_buffer.append(frame_bytes)

    # --- Магічні методи (dunder-методи) ---

    def __len__(self) -> int:
        """Кількість кадрів, що знаходяться у буфері інтерфейсу."""
        return len(self.__frame_buffer)

    def __getitem__(self, index: Union[int, slice]) -> Union[int, List[int]]:
        """Доступ до розміру конкретного кадру або зрізу черги за індексом."""
        return self.__frame_buffer[index]

    def __repr__(self) -> str:
        return (
            f"NetworkInterface(mac_address='{self.__mac_address}', "
            f"mtu={self.__mtu}, speed_mbps={self.__speed_mbps}, "
            f"frames={len(self)})"
        )

    def __str__(self) -> str:
        return (
            f"NIC [{self.__mac_address}] | Швидкість: {self.__speed_mbps:.1f} Мбіт/с | "
            f"MTU: {self.__mtu} Б | Черга: {len(self)} кадрів ({self.total_traffic_bytes} Б)"
        )

    def __eq__(self, other: object) -> bool:
        """Інтерфейси вважаються рівними за збігу MAC, MTU та швидкості."""
        if not isinstance(other, NetworkInterface):
            return False
        return (
            self.__mac_address == other.mac_address
            and self.__mtu == other.mtu
            and math.isclose(self.__speed_mbps, other.speed_mbps, rel_tol=1e-9)
        )

    def __lt__(self, other: object) -> bool:
        """Порівняння 'менше' виконується за бітовою швидкістю порту."""
        if not isinstance(other, NetworkInterface):
            return NotImplemented
        return self.__speed_mbps < other.speed_mbps

    def __add__(self, other: object) -> "NetworkInterface":
        """
        Агрегація каналів (Link Aggregation / LACP):
        - сумує бітові швидкості обох портів;
        - обирає спільний безпечний MTU як мінімум з двох значень;
        - об'єднує черги кадрів (за потреби фрагментує кадри під новий MTU).
        """
        if not isinstance(other, NetworkInterface):
            return NotImplemented

        common_mtu = min(self.__mtu, other.mtu)
        aggregated_speed = self.__speed_mbps + other.speed_mbps

        merged_frames: List[int] = []
        for size in self.__frame_buffer + other.frame_buffer:
            if size <= common_mtu:
                merged_frames.append(size)
            else:
                # Фрагментація кадру, якщо його розмір перевищує спільний MTU
                remaining = size
                while remaining > 0:
                    chunk = min(remaining, common_mtu)
                    merged_frames.append(chunk)
                    remaining -= chunk

        return NetworkInterface(
            mac_address=self.__mac_address,
            mtu=common_mtu,
            speed_mbps=aggregated_speed,
            frame_buffer=merged_frames,
        )


class FiberInterface(NetworkInterface):
    """Спеціалізований оптичний порт (SFP/SFP+) із контролем довжини хвилі випромінювання."""

    _MIN_WAVELENGTH_NM = 800.0
    _MAX_WAVELENGTH_NM = 1650.0

    def __init__(
        self,
        mac_address: str,
        mtu: int,
        speed_mbps: float,
        wavelength_nm: float,
        frame_buffer: Optional[List[int]] = None,
    ) -> None:
        super().__init__(mac_address, mtu, speed_mbps, frame_buffer)
        self.__wavelength_nm: float = 0.0
        self.wavelength_nm = wavelength_nm

    @property
    def wavelength_nm(self) -> float:
        """Робоча довжина хвилі оптичного трансивера у нанометрах."""
        return self.__wavelength_nm

    @wavelength_nm.setter
    def wavelength_nm(self, value: Union[int, float]) -> None:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise TypeError("Довжина хвилі має бути числовим значенням.")
        if not (self._MIN_WAVELENGTH_NM <= value <= self._MAX_WAVELENGTH_NM):
            raise ValueError(
                f"Довжина хвилі {value} нм поза робочим діапазоном "
                f"{int(self._MIN_WAVELENGTH_NM)}..{int(self._MAX_WAVELENGTH_NM)} нм."
            )
        self.__wavelength_nm = float(value)

    def get_optical_band(self) -> str:
        """Визначає стандартний оптичний діапазон за довжиною хвилі."""
        if self.__wavelength_nm < 1000.0:
            return "MMF 850 нм"
        if 1260.0 <= self.__wavelength_nm <= 1360.0:
            return "O-band SMF"
        if 1530.0 <= self.__wavelength_nm <= 1565.0:
            return "C-band SMF"
        return "CWDM/DWDM діапазон"

    def __repr__(self) -> str:
        return (
            f"FiberInterface(mac_address='{self.mac_address}', "
            f"mtu={self.mtu}, speed_mbps={self.speed_mbps}, "
            f"wavelength_nm={self.__wavelength_nm}, frames={len(self)})"
        )

    def __str__(self) -> str:
        base_info = super().__str__()
        return (
            f"{base_info} | Оптика: {self.__wavelength_nm:.1f} нм "
            f"({self.get_optical_band()})"
        )