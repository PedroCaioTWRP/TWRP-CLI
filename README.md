# TWRP-CLI-Mobile

**USB Device Manager for Termux**

TWRP CLI é uma ferramenta de terminal para diagnóstico e identificação
de dispositivos Android e USB/OTG.

## Recursos

- Detecção automática de dispositivos USB.
- Monitoramento ADB.
- Identificação de fabricante, marca e modelo via ADB.
- Informações de armazenamento.
- Navegador de arquivos.
- Analisador de arquivos ZIP.
- Interface interativa no terminal.

## Requisitos

- Android com Termux.
- Python 3.
- Android-tools (ADB).
- Termux:API para recursos USB compatíveis.

## Instalação

```bash
git clone https://github.com/PedroCaioTWRP/TWRP-CLI.git
cd TWRP-CLI
bash install.sh
```

## Iniciar

```bash
twrp
```

## Observação

A identificação detalhada do celular depende de acesso ADB autorizado.
A detecção USB genérica não garante a identificação exata do modelo.

TWRP CLI é uma ferramenta independente para Termux.
Não é o recovery oficial Team Win Recovery Project e não executa
operações reais de recovery, flash ou wipe.

## Versão

5.0.0
