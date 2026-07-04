"""
Limitador de taxa simples e thread-safe.

Garante um intervalo minimo entre os INICIOS de chamadas concorrentes a' API.
Com varias threads processando paginas ao mesmo tempo, isso espaca o disparo
das requisicoes (respeitando o limite por minuto) sem serializar a espera de
rede: enquanto uma chamada aguarda resposta, outra ja pode ter comecado.
"""

from __future__ import annotations

import threading
import time


class RateLimiter:
    def __init__(self, intervalo_seg: float):
        self.intervalo = max(0.0, float(intervalo_seg))
        self._lock = threading.Lock()
        self._proximo = 0.0  # instante (monotonic) liberado para o proximo inicio

    def aguardar(self) -> None:
        """Reserva o proximo 'slot' de disparo e dorme o necessario ate ele."""
        if self.intervalo <= 0:
            return
        with self._lock:
            agora = time.monotonic()
            alvo = max(agora, self._proximo)
            self._proximo = alvo + self.intervalo
        espera = alvo - time.monotonic()
        if espera > 0:
            time.sleep(espera)
