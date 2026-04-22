# A4 Cipher

Uma cifra de substituição baseada no *Four Fours Problem* — a curiosidade matemática de que qualquer inteiro de 0 a 100 pode ser expresso usando exatamente quatro algarismos 4.

Cada caractere da mensagem é mapeado para sua posição no alfabeto, e essa posição é representada por uma expressão algébrica com exatamente **quatro tokens `A`** (onde `A` simboliza o dígito `4`).

## Operadores

| Símbolo | Operação | Exemplo |
|---|---|---|
| `A` | Operando (= 4) | `A` → 4 |
| `AA` | Concatenação (= 44) | `AA` → 44 |
| `+` `-` | Adição / Subtração | `A+A` → 8 |
| `/` | Divisão real | `A/A` → 1 |
| `.` | Multiplicação | `A.A` → 16 |
| `^` | Potenciação (assoc. direita) | `A^A` → 256 |
| `!` | Fatorial (pós-fixo) | `A!` → 24 |
| `?` | Número triangular (pós-fixo) | `A?` → 10 |
| `√` | Raiz quadrada (pré-fixo) | `√A` → 2 |
| `( )` | Agrupamento | `(A+A).A` → 32 |

## Alfabeto padrão

```
abcdefghijklmnopqrstuvwxyz0123456789 
```

37 caracteres — posições 1 a 37. O espaço ocupa a posição 37, preservando a separação de palavras no ciphertext. O alfabeto é case-insensitive (normalizado para minúsculas).

## Exemplo

```
Alfabeto : abcdefghijklmnopqrstuvwxyz0123456789 (padrão)
Mensagem : "ab"

a → posição 1 → AA/AA     (44/44 = 1)
b → posição 2 → A/A+A/A   (1+1  = 2)

Cifrado  : AA/AA A/A+A/A
```

## Estrutura do projeto

```
A4 Cipher/
├── app/
│   ├── cipher.py        # Lógica da cifra: tabela de tokens, parser, encode/decode
│   ├── app.py           # Servidor Flask com rate-limit e size-limit
│   ├── requirements.txt
│   └── templates/
│       └── index.html   # Interface web
└── docs/
    └── a4-cipher-docs.html  # Especificação completa
```

## Como rodar

```bash
cd app
pip install -r requirements.txt
python app.py
```

Acesse `http://localhost:5000`. A documentação está em `docs/a4-cipher-docs.html`.

## API

### `POST /encode`
```json
{ "message": "hello world", "alphabet": "abcdefghijklmnopqrstuvwxyz0123456789 " }
```

### `POST /decode`
```json
{ "ciphertext": "A!+(A+A)/A ...", "alphabet": "abcdefghijklmnopqrstuvwxyz0123456789 " }
```

Limites: 30 req/min por IP · mensagem ≤ 2 KB · ciphertext ≤ 200 KB.

---

Autoria: **AltDel**
