<p align="center">
  <img src="https://raw.githubusercontent.com/bressix/bressix/main/bressix_LABs_01.png" alt="bressix LABs" width="500"/>
</p>

# Bressix Meshtastic Configurator

> A small, practical TOML-based configuration helper for Meshtastic nodes.
>
> Um configurador simples e prático de nós Meshtastic, baseado em TOML.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Version](https://img.shields.io/badge/Version-0.3.5.0-blueviolet)
![Status](https://img.shields.io/badge/Status-Field%20Tested-orange)
![License](https://img.shields.io/badge/License-GPLv3-green)

---

*Portuguese (PT-BR) is available in the expandable sections below.*

## Overview

**BRESSIX Meshtastic Configurator** configures Meshtastic nodes using a documented TOML file and the official Meshtastic Python CLI. It previews differences before writing, applies only the required changes, exports and restores YAML backups, and offers readable device-information views.

The goal is to solve a simple, recurring problem—not to replace the Meshtastic app or CLI. **Firmware flashing is not supported.** Use the [official Meshtastic Web Flasher](https://flasher.meshtastic.org/) for firmware installation or updates.

<details>
<summary><strong>PT-BR</strong></summary>

O **BRESSIX Meshtastic Configurator** configura nós Meshtastic por meio de um arquivo TOML documentado e do CLI Python oficial do Meshtastic. Permite visualizar diferenças antes da gravação, aplicar somente as alterações necessárias, exportar e restaurar backups YAML e consultar informações do dispositivo de forma legível.

A proposta é resolver um problema prático e recorrente, sem substituir o aplicativo ou o CLI do Meshtastic. **A ferramenta não grava firmware.** Para instalar ou atualizar o firmware, utilize o [Meshtastic Web Flasher](https://flasher.meshtastic.org/).

</details>

## Requirements & Quick Start

- Python **3.11+** (for built-in `tomllib`) and **PyYAML** for YAML restore (installed by the official Meshtastic CLI dependency set).
- Official Meshtastic Python CLI, installed and available as `meshtastic` in `PATH`.
- A supported Meshtastic node connected through a serial port (for online operations).

Install the CLI:

```bash
python3 -m pip install "meshtastic[cli]"
```

Edit the required `long_name` and `short_name` fields in `node.toml`, review the LoRa region, and preview the changes before applying:

```bash
# Preview current → desired settings; no writes
python3 meshcfg.py node.toml --port /dev/ttyACM0

# Apply the changes after [y/N] confirmation (automatic pre-write backup)
python3 meshcfg.py node.toml --port /dev/ttyACM0 --apply
```

Replace `/dev/ttyACM0` with your device port (for example, `COM4` on Windows). Use `python` instead of `python3` if appropriate for your environment.

<details>
<summary><strong>PT-BR</strong></summary>

Requisitos: Python **3.11+**, PyYAML para restauração YAML (dependência do CLI), CLI Python oficial do Meshtastic disponível no `PATH` e um nó conectado pela porta serial para as operações online.

Instale o CLI com `python3 -m pip install "meshtastic[cli]"`. Preencha `long_name` e `short_name` no TOML, confira a região LoRa e execute primeiro o comando de prévia, **sem `--apply`**. Para gravar, acrescente `--apply` e confirme com `[y/N]`. O script realiza um backup antes da escrita. No Windows, substitua `/dev/ttyACM0` pela porta correspondente, como `COM4`.

</details>

## Configuration Files

| File | Purpose |
|---|---|
| `node.toml` | English template, general-purpose defaults |
| `node-br.toml` | Same sections and fields, documented in PT-BR, with reference-network settings |

These are **independent templates**, not profiles to be combined. Use either file as the configuration source. Active TOML fields are applied; commented fields leave the device's existing values unchanged. Required fields and supported values are validated before applying changes.

The Brazilian template uses **`ANZ` / `LONG_FAST` / frequency slot `20`** to match the project's reference network. **This is not a universal Brazilian regulatory preset.** Check local regulations and the network's RF settings before transmitting. Neither template contains real device identity keys.

<details>
<summary><strong>PT-BR</strong></summary>

O `node.toml` é o modelo genérico em inglês. O `node-br.toml` possui **as mesmas seções e os mesmos campos**, com comentários em português e valores de referência da nossa rede. Os arquivos são **alternativas independentes**: escolha um deles, sem sobreposição ou herança de configurações.

Campos ativos no TOML são aplicados; campos comentados preservam o valor existente no dispositivo. Os campos obrigatórios e os valores suportados são validados antes da aplicação.

O modelo brasileiro utiliza **`ANZ` / `LONG_FAST` / slot `20`** como referência da rede do projeto, **não como configuração regulamentar universal para o Brasil**. Verifique a regulamentação local e os parâmetros da rede antes de transmitir. Os modelos não contêm chaves reais de identidade dos dispositivos.

</details>

## CLI Reference

| Command | Action |
|---|---|
| `python3 meshcfg.py node.toml --port /dev/ttyACM0` | Compare current and desired settings; preview only |
| `python3 meshcfg.py node.toml --port /dev/ttyACM0 --apply` | Back up and apply required changes |
| `python3 meshcfg.py node-br.toml --port /dev/ttyACM0 --apply` | Apply the PT-BR reference template |
| `python3 meshcfg.py backups/BREX_M5STACK_CARDPUTER_ADV_20261202_085915.yaml --port /dev/ttyACM0 --apply` | Restore YAML with automatic pre-restore backup; identity keys optional |
| `python3 meshcfg.py --port /dev/ttyACM0 --backup` | Export a backup without modifying the node |
| `python3 meshcfg.py --port /dev/ttyACM0 --verify` | Show selected configuration and node settings |
| `python3 meshcfg.py --port /dev/ttyACM0 --verify-extra` | Include hardware information, telemetry, and known nodes |
| `python3 meshcfg.py --port /dev/ttyACM0 --secrets` | Show **only** secrets returned by the node |
| `python3 meshcfg.py --port /dev/ttyACM0 --verify --secrets` | Show essential settings including secrets |
| `python3 meshcfg.py --port /dev/ttyACM0 --verify-extra --secrets` | Show expanded information including secrets |
| `python3 meshcfg.py node.toml --port /dev/ttyACM0 --offline` | Validate TOML and preview commands without connecting |

`--verify`, `--verify-extra`, `--secrets`, and `--backup` are read-only operations. `--verify` **displays the device's current state**; it is not a pass/fail audit against the TOML. Use `--backup-dir PATH` to choose where backups are stored. `--yes` skips the ordinary apply confirmation, but **never** the separate identity-key opt-in for a YAML restore.

<details>
<summary><strong>PT-BR</strong></summary>

O comando normal compara a configuração atual com o TOML e mostra o plano, sem escrever no nó. `--apply` realiza backup, solicita confirmação e aplica somente as diferenças necessárias.

`--backup` exporta a configuração sem precisar de um TOML. `--verify` mostra as configurações relevantes do dispositivo; `--verify-extra` acrescenta informações de hardware, telemetria e nós conhecidos. `--secrets` sozinho exibe somente informações sensíveis; combinado com as consultas, inclui esses dados na saída. `--offline` valida o TOML e apresenta os comandos sem conectar ao equipamento.

**`--verify` não compara o nó com o TOML nem emite um veredito de sucesso ou falha.** Para escolher outra pasta de backup, use `--backup-dir PATH`. O parâmetro `--yes` dispensa a confirmação comum do `--apply`, mas **não** a confirmação específica para importar chaves de identidade de um YAML.

</details>

## Backups & Security

Before an `--apply` that requires writes, the script exports the existing configuration. Backups can also be created independently with `--backup`:

```text
backups/BREX_M5STACK_CARDPUTER_ADV_20261202_085915.yaml
```

The file name uses the **current** short name, hardware model, and local timestamp (`YYYYMMDD_HHMMSS`). Existing files are never overwritten. Exports use the official CLI's YAML format. To restore one, provide its `.yaml` or `.yml` path with `--apply`. YAML restore requires a first `[y/N]` confirmation and a pre-restore backup. If `config.security` contains private/public identity keys, a **second `[y/N]` prompt** asks whether to import them. The default is **No**, preserving the current device identity while restoring other settings (including channel PSKs). A private temporary copy is used when keys are excluded; the original backup remains unchanged. `--yes` does not bypass identity-key consent. Restores are not selectively compared field by field.

**Backups may include private identity keys, channel PSKs, and credentials.** Keep `backups/` outside Git (the included `.gitignore` covers it), protect any copies, and never publish raw backups or `--secrets` output. Normal inspection modes hide sensitive values; explicitly requesting `--secrets` reveals only those available in the device response.

<details>
<summary><strong>PT-BR</strong></summary>

Antes de um `--apply` com alterações, o script exporta a configuração existente. Também é possível executar `--backup` a qualquer momento, sem gravar nada no dispositivo. O nome do arquivo usa o **nome curto atual**, o modelo de hardware e a data/hora local. Arquivos existentes nunca são sobrescritos.

Os backups usam o formato YAML exportado pelo CLI oficial. Para restaurar um YAML, indique o arquivo e use `--apply`. O script solicita a confirmação padrão `[y/N]`, realiza backup prévio e, se houver chaves de identidade (`config.security`), faz uma **segunda pergunta `[y/N]`**. A resposta padrão é **não**, preservando a identidade atual; PSKs dos canais e demais configurações continuam sendo restauradas. O YAML original não é alterado. `--yes` não dispensa a confirmação sobre chaves de identidade. Backups podem conter chaves privadas, PSKs de canais e credenciais: mantenha a pasta `backups/` fora do Git, proteja as cópias e nunca publique backups ou saídas de `--secrets`. As consultas normais ocultam dados sensíveis.

</details>

## Validation & Scope

The core workflow—configuration preview, selective application, backup export, and readback after power cycling—has been tested with **M5Stack Cardputer-Adv** running **Meshtastic 2.8.3.65961e2**. YAML restore is newly implemented and has been tested locally with simulated CLI calls, **not yet validated on a physical node**. This does not establish compatibility with every device, firmware version, or advanced configuration field. Some supported settings may require a restart or behave differently across hardware.

The utility intentionally has **no firmware flashing, profile management, or graphical interface**. It relies on the official Meshtastic CLI and reports its command results; a successful write command alone is not proof of persistence.

<details>
<summary><strong>PT-BR</strong></summary>

O fluxo principal — prévia, gravação seletiva, exportação de backup e releitura após reinicialização por ciclo de alimentação — foi testado no **M5Stack Cardputer-Adv**, com **Meshtastic 2.8.3.65961e2**. A restauração YAML foi testada localmente com simulações do CLI, **ainda sem validação física**. Isso não comprova compatibilidade com todos os hardwares, versões de firmware ou campos avançados. Algumas configurações podem exigir reinicialização ou variar conforme o equipamento.

A ferramenta deliberadamente **não realiza flashing, gerenciamento de perfis nem oferece interface gráfica**. Utiliza o CLI oficial do Meshtastic; o sucesso de um comando de escrita, isoladamente, não comprova persistência.

</details>

## Disclaimer & License

Provided **"AS IS"**, without warranty. Use and modification are at your own risk; see the [workspace disclaimer](../../README.md#disclaimer). Unless otherwise specified, this project follows the workspace's **GNU GPL v3.0** license. See [`LICENSE`](../../LICENSE).

<details>
<summary><strong>PT-BR</strong></summary>

Fornecido **"no estado em que se encontra"**, sem garantias. O uso e as modificações são de responsabilidade do usuário; consulte a [isenção de responsabilidade do workspace](../../README.md#disclaimer). Salvo indicação em contrário, o projeto segue a licença **GNU GPL v3.0** do repositório principal. Consulte [`LICENSE`](../../LICENSE).

</details>

---

Copyright (C) 2026 **bressix LABs**
