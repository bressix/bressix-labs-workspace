<p align="center">
  <img src="https://raw.githubusercontent.com/bressix/bressix/main/bressix_LABs_01.png" alt="bressix LABs" width="500"/>
</p>

# CH552 bressix MacroPad

> Firmware adaptation for a generic CH552G-based USB MacroPad with six keys, six RGB LEDs and a rotary encoder.
>
> Adaptação de firmware para um MacroPad USB genérico com CH552G, seis teclas, seis LEDs RGB e encoder rotativo.

![MCU](https://img.shields.io/badge/MCU-CH552G-blue)
![Toolchain](https://img.shields.io/badge/Toolchain-SDCC-blueviolet)
![Status](https://img.shields.io/badge/Status-Recovered%20Baseline-orange)
![License](https://img.shields.io/badge/License-CC%20BY--SA%203.0-green)

---

*As versões em PT-BR estão disponíveis nos blocos expansíveis de cada seção.*

## Overview

This project is based on [CH552-MacroPad-plus](https://github.com/wagiminator/CH552-MacroPad-plus) by Stefan Wagner (Wagiminator).

The original firmware was designed for different hardware and required modifications to operate on this particular PCB.

An Arduino-based implementation using CH55xDuino was also attempted but abandoned after repeated firmware and USB enumeration issues. The native SDCC implementation was retained.

<p align="center">
  <img src="docs/ch552_board_01.jpg" alt="Assembled MacroPad" width="600"/>
</p>

<details>
<summary><strong>PT-BR</strong></summary>

Este projeto é baseado no [CH552-MacroPad-plus](https://github.com/wagiminator/CH552-MacroPad-plus), de Stefan Wagner (Wagiminator).

O firmware original foi desenvolvido para outro hardware e precisou de adaptações para funcionar nesta PCB.

Também foi tentada uma implementação com Arduino e CH55xDuino, abandonada após problemas recorrentes de firmware e enumeração USB. A implementação nativa em SDCC foi mantida.

</details>

## Hardware

- MCU: CH552G
- Six mechanical keys with hot-swap sockets
- Six addressable RGB LEDs (GRB)
- Rotary encoder with push button
- USB-C connector and USB HID interface

<details>
<summary><strong>PT-BR</strong></summary>

- MCU: CH552G
- Seis teclas mecânicas com soquetes hot-swap
- Seis LEDs RGB endereçáveis (GRB)
- Encoder rotativo com botão
- Conector USB-C e interface USB HID

As fotografias, o mapeamento GPIO e a disposição das teclas apresentados abaixo são comuns às duas versões.

</details>

### PCB photographs

<p align="center">
  <img src="docs/ch552_board_02.jpg" alt="MacroPad without top cover" width="600"/>
</p>

<p align="center">
  <img src="docs/ch552_board_03.jpg" alt="PCB without switches" width="600"/>
</p>

<p align="center">
  <img src="docs/ch552_board_04.jpg" alt="PCB underside" width="600"/>
</p>

### GPIO mapping

| Function | GPIO |
|---|---|
| KEY1 | P1.1 |
| KEY2 | P1.7 |
| KEY3 | P1.6 |
| KEY4 | P1.5 |
| KEY5 | P1.4 |
| KEY6 | P3.2 |
| Encoder A | P3.1 |
| Encoder B | P3.0 |
| Encoder SW | P3.3 |
| NeoPixel | P3.4 |

### Key layout

```text
+---+---+---+    -------
| 1 | 2 | 3 |   /       \
+---+---+---+  | Encoder |
| 4 | 5 | 6 |   \       /
+---+---+---+    -------
```

## Firmware modifications

The following changes were introduced during hardware adaptation and testing:

- GPIO assignments adapted to the target PCB.
- NeoPixel count reduced from 18 to 6.
- USB manufacturer and product strings customized.
- Custom key macros.
- HID report descriptor and transmission adjustments.
- HID actions prioritized over NeoPixel updates for keys 1 and 2.

Some USB-related changes were introduced experimentally during troubleshooting. Their individual necessity has not been established.

<details>
<summary><strong>PT-BR</strong></summary>

As seguintes alterações foram introduzidas durante a adaptação e os testes:

- Mapeamento GPIO adaptado à PCB.
- Quantidade de NeoPixels reduzida de 18 para 6.
- Identificação USB de fabricante e produto personalizada.
- Macros de teclado personalizadas.
- Ajustes no descritor e na transmissão dos relatórios HID.
- Ações HID priorizadas em relação à atualização dos NeoPixels nas teclas 1 e 2.

Algumas alterações USB foram introduzidas experimentalmente durante o diagnóstico. A necessidade individual de cada uma ainda não foi estabelecida.

</details>

## USB identification

| Parameter | Value |
|---|---|
| VID | 1189 |
| PID | 8890 |
| Manufacturer | bressix |
| Product | MacroPad |
| Serial | CH552xHID |

<details>
<summary><strong>PT-BR</strong></summary>

A tabela acima apresenta os identificadores USB (VID e PID em hexadecimal), fabricante, produto e número de série do firmware recuperado.

</details>

## Firmware customization

Key and encoder actions are defined in:

`firmware/macropad_plus.c`

Hardware configuration is defined in:

`firmware/src/config.h`

<details>
<summary><strong>PT-BR</strong></summary>

As ações das teclas e do encoder são definidas em `firmware/macropad_plus.c`.

A configuração de hardware é definida em `firmware/src/config.h`.

</details>

## Compilation

The firmware uses the SDCC toolchain and a 16 MHz internal clock.

Required tools:

- SDCC
- GNU Make
- GNU objcopy

From this project directory (`firmware/ch552_bressix_macropad/`):

```bash
cd firmware
make bin
```

The resulting binary is `macropad_plus.bin`.

A recovered firmware binary is included in this project.

<details>
<summary><strong>PT-BR</strong></summary>

O firmware utiliza a toolchain SDCC e clock interno de 16 MHz.

Ferramentas necessárias: SDCC, GNU Make e GNU objcopy.

Execute os comandos acima a partir do diretório deste projeto (`firmware/ch552_bressix_macropad/`). O binário resultante é `macropad_plus.bin`. Uma cópia do firmware recuperado está incluída neste projeto.

</details>

## Flashing

The CH552 native USB bootloader can be accessed using the hardware recovery procedure described below.

Using ch55xtool:

```bash
sudo ch55xtool -f firmware/macropad_plus.bin -r -v
```

The command above assumes execution from this project directory.

Disconnect and reconnect the device normally after flashing.

During recovery, `ch55xtool` reported an I/O error during finalization after reporting that flashing was complete. In that specific case, the firmware enumerated normally after reconnection. This error alone does not establish that flashing succeeded.

<details>
<summary><strong>PT-BR</strong></summary>

O bootloader USB nativo do CH552 pode ser acessado pelo procedimento de recuperação descrito abaixo.

Utilize o comando `ch55xtool` acima a partir do diretório deste projeto. Desconecte e reconecte o dispositivo normalmente após a gravação.

Durante a recuperação, foi observado um erro de entrada/saída na finalização do `ch55xtool`, após a indicação de gravação concluída. Nesse caso específico, o firmware enumerou normalmente após a reconexão. Esse erro, isoladamente, não comprova que a gravação foi bem-sucedida.

</details>

## Bootloader recovery

If the device stops enumerating after flashing, the native USB bootloader can be entered directly through the PCB.

<p align="center">
  <img src="docs/ch552_board_05.jpg" alt="CH552G and SW2 footprint" width="600"/>
</p>

With USB disconnected:

1. Temporarily bridge the upper SW2 pad (USB D+, pin 12) to pin 16 (V33).
2. Connect the USB cable while maintaining the bridge.
3. Remove the bridge after bootloader enumeration.

<p align="center">
  <img src="docs/curto_ch552_anti-brick.jpg" alt="Hardware bootloader recovery" width="600"/>
</p>

The bootloader should enumerate as:

```text
4348:55e0 WinChipHead
```

This procedure was physically validated on the target PCB.

Avoid applying USB VBUS (5 V) directly to D+.

<details>
<summary><strong>PT-BR</strong></summary>

Se o dispositivo deixar de enumerar após a gravação, o bootloader USB nativo pode ser acessado diretamente pela PCB.

Com o USB desconectado:

1. Faça uma ponte temporária entre o pad superior de SW2 (USB D+, pino 12) e o pino 16 (V33).
2. Conecte o cabo USB mantendo a ponte.
3. Remova a ponte após a enumeração do bootloader.

O bootloader deve aparecer como `4348:55e0 WinChipHead`.

O procedimento ilustrado acima foi validado fisicamente nesta PCB. **Não aplique os 5 V de VBUS diretamente em D+.**

</details>

## Project status

This project is provided as a reference for this specific hardware.

It is not an actively maintained firmware platform. No further architectural development or Arduino migration is planned.

USB enumeration of the recovered SDCC firmware has been confirmed under Linux. Full functional and Windows compatibility testing remains pending.

<details>
<summary><strong>PT-BR</strong></summary>

Este projeto é disponibilizado como referência para este hardware específico.

Não se trata de uma plataforma de firmware com manutenção ativa. Não há previsão de desenvolvimento arquitetural adicional ou migração para Arduino.

A enumeração USB do firmware SDCC recuperado foi confirmada em Linux. Os testes funcionais completos e de compatibilidade com Windows permanecem pendentes.

</details>

## Disclaimer

The [workspace disclaimer](../../README.md#disclaimer) applies to this project. Compiling, flashing and hardware recovery are performed at your own risk.

<details>
<summary><strong>PT-BR</strong></summary>

O [aviso de isenção de responsabilidade do workspace](../../README.md#disclaimer) aplica-se a este projeto. A compilação, a gravação e a recuperação de hardware são realizadas por sua conta e risco.

</details>

## Credits and license

Original project:

- Stefan Wagner (Wagiminator)
- https://github.com/wagiminator/CH552-MacroPad-plus

Hardware adaptation and testing:

- bressix LABs

Original source code attribution and licensing are retained. This project retains the **CC BY-SA 3.0 Unported** license as an exception to the workspace default. See [LICENSE](LICENSE).

<details>
<summary><strong>PT-BR</strong></summary>

Projeto original: Stefan Wagner (Wagiminator) — [CH552-MacroPad-plus](https://github.com/wagiminator/CH552-MacroPad-plus).

Adaptação de hardware e testes: bressix LABs.

A atribuição e a licença originais são preservadas. Este projeto mantém a licença **CC BY-SA 3.0 Unported**, como exceção à licença padrão do workspace. Consulte o arquivo [LICENSE](LICENSE).

</details>

---

Copyright (C) 2026 **bressix LABs** — hardware adaptation and documentation. Original attribution retained.
