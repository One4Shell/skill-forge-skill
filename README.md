# skill-forge

Installa lo skill agentico **skill-forge** in qualsiasi progetto: `SKILL.md`,
i documenti di riferimento in `references/` (guida alla scrittura, schema del
frontmatter, checklist di validazione, esempi), e `scripts/init.sh` per
generare l'ossatura di un nuovo skill in pochi secondi.

Lo skill insegna al tuo agente di coding (Claude Code, OpenCode, Codex,
Cursor e altri 70+) a **progettare, scrivere, validare e impacchettare skill
complete** per agenti AI — seguendo la [Agent Skills specification](https://agentskills.io)
e le convenzioni usate da Anthropic per Claude — invece di produrre ogni
volta un `SKILL.md` improvvisato e incoerente. Vedi
`skills/skill-forge/SKILL.md` per il pattern completo.

## Installazione (consigliata)

Questo repo segue la [Agent Skills specification](https://agentskills.io),
quindi si installa con un solo comando via [`npx skills`](https://github.com/vercel-labs/skills)
— nessun clone, nessuna configurazione:

```bash
npx skills add https://github.com/One4Shell/skill-forge-skill --skill skill-forge
```

`npx skills` rileva automaticamente quali agenti di coding hai installato e
copia (o crea un symlink) lo skill nella directory corretta per ciascuno —
`.agents/skills/` per OpenCode/Codex/Cursor/Amp, `.claude/skills/` per
Claude Code, e così via. Aggiungi `-a <agent>` per un target specifico, o
`-g` per un'installazione globale invece che per progetto.

## Installazione (senza npm)

Se preferisci non dipendere dal CLI `skills`, usa l'installer shell incluso
in questo repo:

```bash
curl -fsSL https://raw.githubusercontent.com/One4Shell/skill-forge-skill/main/install.sh | bash
```

Per passare opzioni attraverso la pipe, usa `bash -s --`:

```bash
curl -fsSL https://raw.githubusercontent.com/One4Shell/skill-forge-skill/main/install.sh | bash -s -- --claude
```

Oppure clona ed eseguilo in locale (nessun accesso di rete richiesto in fase
di installazione):

```bash
git clone https://github.com/One4Shell/skill-forge-skill.git
cd skill-forge-skill
./install.sh --dir /path/to/your/project
```

### Opzioni di `install.sh`

```
--dir <path>     Root del progetto in cui installare (default: directory corrente)
--path <path>    Percorso di installazione custom, relativo a --dir
                  (default: .agents/skills/skill-forge)
--claude         Scorciatoia per --path .claude/skills/skill-forge
--force          Sovrascrive i file esistenti (default: salta i file già presenti)
-h, --help       Mostra l'help
```

Variabili d'ambiente (usate solo nel caso `curl | bash`, cioè senza checkout
locale):

```
SKILL_FORGE_REPO     "owner/repo" GitHub da cui scaricare (default incorporato in install.sh)
SKILL_FORGE_BRANCH   Branch/ref da scaricare (default: main)
```

Entrambi i metodi non sovrascrivono mai i file esistenti a meno che non si
passi `--force`, quindi è sicuro rieseguirli.

## Cosa viene installato

```
skills/skill-forge/                 # layout del repo — scopribile anche come .agents/skills/skill-forge
├── SKILL.md                        # entry point che l'agente legge
├── scripts/
│   ├── init.sh                     # genera un intero repo installabile per un nuovo skill (default), o solo la cartella skill con --bare
│   ├── validate.py                 # valida frontmatter, struttura e lunghezza del SKILL.md
│   └── package_skill.py            # impacchetta uno skill in un archivio .skill/.zip distribuibile
├── references/
│   ├── authoring-guide.md          # come scrivere un SKILL.md efficace (progressive disclosure, ecc.)
│   ├── frontmatter-schema.md       # schema/campi del frontmatter YAML
│   ├── validation-checklist.md     # checklist di revisione pre-rilascio
│   ├── examples.md                 # tre skill di esempio a complessità crescente
│   └── repo-layout.md              # il pattern "repo installabile" (LICENSE+README+install.sh+skills/<nome>/)
└── assets/repo-template/
    ├── README.md.tmpl               # template usato da init.sh per generare il README del nuovo skill
    ├── install.sh.tmpl              # template usato da init.sh per generare l'installer del nuovo skill
    └── LICENSE.tmpl                 # template di licenza (MIT di default)
```

## Dopo l'installazione

Fai puntare il tuo agente a un progetto che contiene lo skill, poi fagli
generare un nuovo skill **già nella stessa struttura installabile di
questo repo** (`LICENSE` + `README.md` + `install.sh` + `skills/<nome>/`):

```bash
bash .agents/skills/skill-forge/scripts/init.sh \
  --name "il-mio-skill" \
  --dir ./output \
  --description "Cosa fa e quando va usato" \
  --owner-repo "tuo-org/il-mio-skill-skill"
```

Il risultato (`./output/il-mio-skill-skill/`) è installabile da subito, una
volta pubblicato su GitHub, sia via `npx skills add <url> --skill
il-mio-skill` sia via il suo stesso `install.sh` — nessuna riorganizzazione
successiva necessaria. Usa `--bare` se invece vuoi solo la cartella dello
skill da incollare in un progetto/monorepo esistente.

Il tuo agente prenderà da lì il `SKILL.md`, guidandoti nell'intervista sui
requisiti, nella scrittura, nella validazione automatica e nell'eventuale
pubblicazione finale.

## License

MIT
