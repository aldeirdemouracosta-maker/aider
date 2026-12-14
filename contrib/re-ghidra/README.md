# Ghidra + aider (nível 1)

Exporta o código decompilado de um binário com o Ghidra (modo headless) e prepara
lotes de funções para o aider analisar, na ordem em que é mais fácil entendê-las:
das funções "folha" para as que as chamam.

Use apenas em software seu ou com autorização (pesquisa, CTF, interoperabilidade).

## Requisitos
- Ghidra (testado contra o código-fonte da versão 12.3) e JDK 21
- Python 3.10+
- aider

## Uso (Windows / PowerShell)
```powershell
$env:GHIDRA_HOME = "C:\ghidra_12.x_PUBLIC"
.\run.ps1 -Binary C:\meus\programa.exe -Out C:\re\programa
cd C:\re\programa
aider --read PROMPT.md --read chunks\chunk_001.c renames.json
```

## Uso (Linux / macOS)
```bash
GHIDRA_HOME=/opt/ghidra ./run.sh ./programa re-out
cd re-out
aider --read PROMPT.md --read chunks/chunk_001.c renames.json
```

Peça ao aider para seguir o `PROMPT.md`. Quando terminar um lote, troque o
`chunk_001.c` pelo seguinte (`/drop` e `/read-only chunks/chunk_002.c`).

## O que cada peça faz
- `ExportDecompiled.java`: script do Ghidra. Escreve `functions/*.c` e `index.json`
  (tamanho e grafo de chamadas).
- `ghidra_to_aider.py`: ordena (callees antes de callers), descarta thunks, externas e
  funções minúsculas, e divide em `chunks/chunk_NNN.c` de até `--max-chars` caracteres.
- `run.ps1` / `run.sh`: ligam as duas etapas.
- `validate_renames.py`: confere o `renames.json` do modelo (identificadores C válidos,
  nomes duplicados, endereços inexistentes, confiança). Nunca aplica nada ao Ghidra.
- `cowork-plugin/ghidra-aider-re`: plugin do Claude Cowork com 3 skills (executar o fluxo,
  revisar renomeações, testar o pipeline).

## Estado dos testes
- `ghidra_to_aider.py` e `validate_renames.py`: 15 testes automatizados
  (`pytest contrib/re-ghidra/tests`).
- `ExportDecompiled.java`: compila contra a API do Ghidra 12.3 (verificado com `javac`
  sobre o código-fonte), mas **nunca foi executado** com um Ghidra real.
- `run.ps1`: **não foi testado** (sem PowerShell no ambiente de desenvolvimento).
  `run.sh`: só a sintaxe foi verificada.
- As sugestões de renomeação do modelo são hipóteses. Revise antes de aplicar.
