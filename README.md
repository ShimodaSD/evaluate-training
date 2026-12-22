# evaluate-training

Dashboard para avaliar treinos de corrida, ciclismo e natação, comparando o treino planejado
da semana (texto copiado do TrainingPeaks) com o que foi realizado (upload de arquivos e API
Garmin).

## Estrutura

```
.
├── apps/
│   ├── api/                 # Backend Python (FastAPI)
│   │   ├── app/
│   │   │   ├── api/         # Rotas HTTP
│   │   │   ├── core/        # Configuração (lida do .env)
│   │   │   ├── db/          # Sessão e base do SQLAlchemy
│   │   │   ├── models/      # Modelos do banco
│   │   │   ├── schemas/     # Schemas Pydantic (entrada/saída)
│   │   │   ├── services/    # Regras de negócio (ex.: planejado x realizado)
│   │   │   └── integrations/garmin/  # Cliente da API Garmin
│   │   └── tests/           # Testes com pytest
│   └── web/                 # Frontend React + TypeScript (Vite)
│       └── src/
│           ├── api/         # Cliente HTTP e tipos da API
│           ├── components/  # Painel, gráfico, formulários (com testes *.test.tsx)
│           ├── hooks/       # Hooks de dados (SWR)
│           ├── lib/         # Formatação de km, pace/velocidade por esporte e datas
│           └── test/        # Setup, fixtures e helpers do Vitest
├── docker-compose.yml       # Postgres + API + Web
├── Makefile                 # Atalhos de desenvolvimento
└── .env.example             # Variáveis de ambiente (inclui credenciais Garmin)
```

## Requisitos

- Docker e Docker Compose, **ou**
- Python 3.12+ com [uv](https://docs.astral.sh/uv/) e Node.js 22+

## Como rodar

```bash
cp .env.example .env   # preencha as credenciais da Garmin
make up                # sobe Postgres, API (8000) e Web (5173)
```

- Frontend: http://localhost:5173
- API: http://localhost:8000/api/health
- Documentação da API: http://localhost:8000/docs

Sem Docker:

```bash
make install
cd apps/api && uv run uvicorn app.main:app --reload
cd apps/web && npm run dev
```

## Log de erros

Erros da IA (Claude, com a resposta crua da API), da Garmin e toda resposta de erro da
API (4xx/5xx) vão para o console e para `logs/api.log` (rotativo: 5 arquivos de 1 MB). Com
Docker o arquivo fica em `./logs/api.log` na raiz do projeto; sem Docker, em
`apps/api/logs/api.log`. Troque o caminho com `LOG_FILE`. Chaves de API nunca são registradas.

```bash
tail -f logs/api.log
```

## Testes e qualidade

```bash
make test     # pytest (api) + vitest (web)
make lint     # ruff + oxlint + prettier + tsc
make format   # formata o código
```

## Banco de dados

As migrações ficam em `apps/api/migrations` (Alembic) e rodam automaticamente
ao subir a API pelo Docker. Sem Docker: `make migrate`.

Para criar uma nova migração depois de alterar os modelos:

```bash
cd apps/api && uv run alembic revision --autogenerate -m "descricao"
```

## API

| Método | Rota | Descrição |
| --- | --- | --- |
| `POST` | `/api/planned-workouts/preview` | Interpreta o texto do TrainingPeaks sem salvar |
| `POST` | `/api/planned-workouts` | Salva um treino planejado (`scheduled_date`, `text`, `title`, `sport`) |
| `GET` | `/api/planned-workouts?start=&end=` | Lista treinos planejados |
| `DELETE` | `/api/planned-workouts/{id}` | Remove um treino planejado |
| `POST` | `/api/activities/upload` | Upload de arquivos `.fit`, `.gpx` ou `.tcx` (campo `files`) |
| `GET` | `/api/activities?start=&end=` | Lista atividades realizadas |
| `DELETE` | `/api/activities/{id}` | Remove uma atividade |
| `GET` | `/api/stats` | Aderência e precisão (distância e alvo) de todo o histórico |
| `GET` | `/api/zones` | Z2 da bike estimada pelos pedais, FC máxima, faixas da corrida e watts na mesma FC por mês |
| `PUT` | `/api/zones/bike-z2` | Confirma a faixa de Z2 da bike (`min_w`, `max_w`) |
| `PUT` | `/api/zones/hr-max` | Informa a FC máxima na corrida (`hr_max`; `null` volta à observada) |
| `GET` | `/api/race` | Prova escolhida, tempo previsto hoje e o que mais limita |
| `PUT` | `/api/race` | Define a prova (`distance_m`, `date`, `goal_s` opcional) |
| `GET` | `/api/garmin/wellness` | Prontidão de hoje pela Garmin: VFC, FC de repouso, sono, Body Battery e estresse |
| `POST` | `/api/recommendation/today?sport=bike` | Treino de hoje sugerido pelo Claude (`bike` ou `run`) |
| `GET` | `/api/weeks/{data}` | Planejado x realizado da semana de treino que contém a data (começa no dia de `WEEK_START_WEEKDAY`; padrão terça) |

### Formato do treino planejado

Texto copiado do TrainingPeaks, um passo por cabeçalho numerado:

```
1. Aquecimento — Z1
2.00 km @ 05:44-06:23 min/km
Zona 1-Zona 2
2. Repeat 5 times
   1. Série principal — VO2
1.20 km @ 04:08-04:15 min/km
Zona 5-Zona 6
   2. Pausa — Passiva
2:30 @ 00:00 min/km
```

O alvo pode ser pace (`min/km` na corrida, `min/100m` na natação), velocidade (`km/h`) ou
potência (`150-180 W`, ideal no rolo, onde a velocidade é virtual), sobre distância
(`2.00 km`, `100 m`) ou duração (`1:00:00`). Ao salvar, escolha o esporte (`run`, `bike` ou
`swim`; padrão `run`).

### Esportes

- Todo alvo é guardado como pace em s/km; o esporte só muda a exibição (min/km, km/h ou
  min/100m). Para um esporte novo basta um rótulo e uma regra de exibição.
- O esporte da atividade vem do arquivo ou da Garmin (`running`, `cycling`, `lap_swimming`...)
  e é normalizado para `run`, `bike`, `swim` ou `other`. GPX sem tipo conta como corrida.
- Cada treino planejado só casa com uma atividade do mesmo esporte no mesmo dia.
- A carga combinada da semana é o tempo total; distâncias aparecem por esporte.

### Como a aderência é calculada

- Quando a atividade tem uma volta por passo (treino estruturado executado no relógio),
  cada passo é comparado com sua volta. Uma volta extra no final é ignorada.
- Caso contrário, compara-se o total; o alvo médio só é avaliado em treinos com um
  único passo de esforço (rodagem contínua).
- Pace dentro da faixa alvo com tolerância de 5 s/km (3 s/100m na natação). Passos de pausa
  não contam.
- Com alvo em W (ciclismo), vale a potência média com tolerância de 5 W em vez do pace.
- Volume é a distância total ou, se algum passo de esforço é por tempo, a duração total.
- Aderência = média entre a nota de volume (`1 - |realizado/planejado - 1|`) e a
  fração de passos no alvo. A partir de 80% o treino conta como cumprido.
- Volume cumprido sem uma volta por passo: aparece **Intensidade não avaliada**, sem nota, e o
  treino não entra na média de aderência.

### Como os objetivos são medidos

O card **Objetivos da semana** e a tabela **Evolução por objetivo** (Estatísticas) medem cada
esporte pelo que ele deve entregar:

- **Bike, ficar em Z2:** tempo dentro, acima e abaixo da sua faixa, confirmada na
  tela **Evolução** (ou definida no `.env` em `BIKE_Z2_MIN_W` e `BIKE_Z2_MAX_W`). Usa a potência segundo a segundo do FIT em média móvel de
  30 s; pausas não contam. Mudar a faixa recalcula o histórico.
- **Corrida, base aeróbica:** pace e FC médios das rodagens.
- **Corrida, tiros e ritmo:** trechos fortes no pace alvo. É treino de qualidade o plano com
  repetições, zona 4 ou mais, ou ritmos mais de 10% diferentes. Corrida sem plano fica de fora.

Atividades importadas antes desta versão não têm os dados segundo a segundo. Em **Evolução**, use
**Reler 16 semanas** (ou `POST /api/garmin/sync?start=AAAA-MM-DD`), ou reenvie os arquivos.

### Zonas e previsão de prova

A tela **Evolução** faz contas fixas, sem IA. Os estudos e os números usados estão citados no topo
de `app/services/zones.py` e `app/services/race.py`, e na própria tela.

- **Z2 da bike:** reta de FC x potência em trechos estáveis de 4 min, nos primeiros 30 min dos
  pedais das últimas 8 semanas. A faixa vai de 72,3% a 81,4% da FC máxima na bike. O app não
  extrapola: se a FC nunca chegou ao teto, ele diz qual pedal fazer. Só vale depois de confirmada.
- **Previsão de prova:** parte do seu melhor trecho de 3, 5, 10 ou 21 km em 16 semanas. Usa Riegel
  (expoente 1,07) até a meia e o modelo com volume semanal de Vickers e Vertosick na maratona. Sem
  um trecho com FC de esforço máximo, a previsão é um piso.
- **O que mais limita:** pausa de 7 dias ou mais em 12 semanas; senão, quanto o seu ritmo cai com a
  distância em relação à média.

São escolhas do app, não dos estudos: o mínimo de dados (3 pedais, 8 trechos, 25 W de variação) e a
janela de 8 semanas.

## Fluxo de trabalho

Crie `feature/*` ou `hotfix/*` a partir da `main` e abra o PR direto para a `main`. Padrões de
código e regras para agentes de IA estão em [AGENTS.md](AGENTS.md).

## Integração Garmin

Usa a [Garmin Connect Personal API](https://developer.garmin.com/gc-developer-program/personal/personal-api/).

1. Crie uma chave em https://connect.garmin.com/app/settings/personalApiToken
   (ela aparece uma única vez; validade de 30 dias a 1 ano).
2. Coloque no `.env`: `GARMIN_PERSONAL_API_KEY=sua-chave`.
3. No topo do painel, clique em **Sincronizar Garmin**
   (ou `POST /api/garmin/sync?start=AAAA-MM-DD&end=AAAA-MM-DD`; padrão: últimos 7 dias).

A sincronização busca as corridas, pedais e natações do período (outros tipos, como
musculação, são ignorados), baixa o arquivo FIT original de cada uma
(com as voltas, para a comparação passo a passo) e ignora atividades já importadas,
inclusive as enviadas antes por upload de arquivo. `/api/health` informa em
`garmin_configured` se a chave foi definida.

## IA (avaliação da semana e treino de hoje)

Os dois cards usam a API da Anthropic (modelo `claude-haiku-5-5`, configurável em
`ANTHROPIC_MODEL`). Cada clique é uma chamada paga; nada é chamado sem você clicar.

1. Crie uma chave em https://platform.claude.com/settings/keys
2. Coloque no `.env`: `ANTHROPIC_API_KEY=sua-chave`

- **Avaliação da IA** (`POST /api/weeks/{data}/analysis`): manda o planejado x realizado da
  semana e mostra um parecer curto: veredito, o que foi bem, o que fugiu do plano e uma
  recomendação.
- **Treino de hoje** (`POST /api/recommendation/today`): junta os dados da página Saúde, as
  atividades das últimas 4 semanas na Garmin e o plano da semana, e devolve prontidão, treino
  sugerido e motivo. Escolha **Ciclismo** (padrão, alvos em watts e Z2) ou **Corrida**. Uma
  fonte da Garmin fora do ar aparece como "sem dados" e não trava a recomendação.
