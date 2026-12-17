# LogicQuest — Frontend

The web app for **LogicQuest**, a gamified platform for learning Python and logical thinking through coding challenges, step-by-step code visualization and rewards.

> **Status: in development — running on mock data.**
> Every screen, navigation path and interaction works, but the data (user, map, challenges, test results, run output, code traces, badges) comes from local mock files in `src/data/`. Connecting to the real backend is the next major task — see [Backend integration plan](#backend-integration-plan).

---

## Tech stack

| Tool | Version | Why |
|---|---|---|
| [Next.js](https://nextjs.org/) (App Router) | 16.x | React framework: file-based routing, layouts, Server Components, loading/error/404 files |
| [React](https://react.dev/) | 19.x | UI library (Next.js is built on React) |
| [TypeScript](https://www.typescriptlang.org/) | 5.x | Types catch mistakes while typing and document the data shapes |
| [Tailwind CSS](https://tailwindcss.com/) | 4.x | Utility classes; design tokens live in `globals.css` |
| [@monaco-editor/react](https://github.com/suren-atoyan/monaco-react) | latest | The VS Code editor, used for writing Python |
| [lucide-react](https://lucide.dev/) | latest | Icons |
| [clsx](https://github.com/lukeed/clsx) + [tailwind-merge](https://github.com/dcastil/tailwind-merge) | latest | Combine class names and resolve Tailwind conflicts (`cn()` helper) |

All tools are free and open source.

> **Note on the stack:** the project spec says *React + TypeScript*. This app uses **Next.js**, which is built on React, so it meets that requirement and adds routing and project structure on top.

---

## Getting started

### Requirements
- **Node.js 20 or newer** (LTS recommended) — check with `node -v`
- **Git**

### Run it locally (Windows PowerShell)

```powershell
git clone https://github.com/TechNova0-7/logicquest.git
cd logicquest
git checkout feature/frontend
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000**.

### Scripts

| Command | What it does |
|---|---|
| `npm run dev` | Start the development server with hot reload |
| `npm run lint` | Check the code with ESLint (likely bugs, unused imports, missing keys) |
| `npm run build` | Build the production version and type-check **every** file |
| `npm run start` | Run the production build locally (after `npm run build`) |

**Before every commit or pull request:** run `npm run lint` and `npm run build`. Dev mode only checks the pages you open; the build checks everything.

---

## Pages

| URL | Page | File |
|---|---|---|
| `/` | **Dashboard** — greeting, level/XP, streak, solved count, up next, world progress | `src/app/(main)/(home)/page.tsx` |
| `/map` | **World map** — winding path of questions | `src/app/(main)/map/page.tsx` |
| `/practice` | **Practice** — every challenge, filter by topic, hide solved | `src/app/(main)/practice/page.tsx` |
| `/badges` | **Badges** — earned and locked badges | `src/app/(main)/badges/page.tsx` |
| `/me` | **Profile** — level, stats, world progress, recent badges | `src/app/(main)/me/page.tsx` |
| `/challenge/[id]` | **Challenge** — problem, editor, Run output, tests, hints | `src/app/challenge/[id]/page.tsx` |
| `/challenge/[id]/run` | **See my code run** — step-by-step visualizer | `src/app/challenge/[id]/run/page.tsx` |
| `/challenge/[id]/solved` | **Solved!** — stars, XP, streak, new badge, next question | `src/app/challenge/[id]/solved/page.tsx` |
| any unknown URL | **404** — friendly "not found" page | `src/app/not-found.tsx` |

Try it: **http://localhost:3000/challenge/palindrome** — the only challenge with full mock content. Other challenges show the 404 page until their content exists.

### URL parameters

| Parameter | Used on | Example | Effect |
|---|---|---|---|
| `?from=` | `/challenge/[id]` | `?from=practice` | Sets the header's back button: `map` (default), `practice` or `dashboard`. Unknown values fall back to Map. |
| `?hints=` | `/challenge/[id]/solved` | `?hints=1` | Hints used, for the XP and stars. Clamped between 0 and the challenge's hint count. |

Both are read on the server and **never trusted as-is**: unknown or invalid values fall back to safe defaults.

### Routing notes
- A folder with a `page.tsx` becomes a URL.
- **Brackets `( )` = route group.** The folder groups files but does **not** appear in the URL.
  - `(main)` shares the TopBar + navigation layout across Dashboard, Map, Practice, Badges and Me.
  - `(home)` gives the dashboard its own folder, so its loading skeleton applies to the dashboard only.
- **Square brackets `[ ]` = dynamic route.** `[id]` is one page that handles every challenge (`/challenge/palindrome`, `/challenge/fizzbuzz`, …).
- Challenge pages live outside `(main)`, so they use their own header instead of the shared navigation.

### Special files (Next.js picks these up by name)

| File | Shown when | Where |
|---|---|---|
| `loading.tsx` | A page's data is still loading | One per page, shaped like that page (Next.js uses the closest one up the folder tree) |
| `error.tsx` | Something on a page crashes | `src/app/error.tsx` — "Something went wrong" with **Try again** and **Dashboard** |
| `not-found.tsx` | Unknown URL, or code calls `notFound()` | `src/app/not-found.tsx` — 404 with **Dashboard** and **← Go back** |

---

## Folder structure

```
frontend/
├── src/
│   ├── app/                          Pages and layouts (each folder = a URL)
│   │   ├── layout.tsx                Root layout: fonts, yellow background (all pages)
│   │   ├── globals.css               Tailwind + design tokens (colours, shadows, radius)
│   │   ├── error.tsx                 Error screen (any page)
│   │   ├── not-found.tsx             404 page
│   │   ├── (main)/                   Pages with TopBar + navigation
│   │   │   ├── layout.tsx            TopBar + BottomNav
│   │   │   ├── (home)/               Dashboard  →  /
│   │   │   │   ├── page.tsx
│   │   │   │   └── loading.tsx
│   │   │   ├── map/                  page.tsx + loading.tsx  →  /map
│   │   │   ├── practice/             page.tsx + loading.tsx  →  /practice
│   │   │   ├── badges/               page.tsx + loading.tsx  →  /badges
│   │   │   └── me/                   page.tsx + loading.tsx  →  /me
│   │   └── challenge/[id]/
│   │       ├── page.tsx              /challenge/[id]
│   │       ├── run/page.tsx          /challenge/[id]/run
│   │       └── solved/page.tsx       /challenge/[id]/solved
│   │
│   ├── components/
│   │   ├── ui/                       Small reusable building blocks
│   │   ├── layout/                   App shell (TopBar, navigation)
│   │   ├── map/                      World map pieces
│   │   ├── challenge/                Challenge page pieces
│   │   ├── visualizer/               "See my code run" pieces
│   │   └── practice/                 Practice page pieces
│   │
│   ├── data/                         MOCK DATA — replaced by API calls later
│   ├── lib/                          Helper functions and game rules (no UI)
│   └── types/                        TypeScript types = the data contract with the backend
│
└── package.json
```

---

## Components

### `components/ui` — building blocks
| Component | Purpose |
|---|---|
| `Button` | Chunky button with variants `primary` (blue), `pink`, `white`. Also exports `buttonClasses()` so a `<Link>` can look like a button. Text can't be accidentally selected (`select-none`). |
| `Card` | White or coloured box with border and hard shadow. Tones: `paper`, `brand`, `hot`, `soft`. |
| `Badge` | Small pill label (`+15 XP`, `LOOPS`, `NOT YET`). Tones: `sun`, `soft`, `paper`, `danger`, `success`. |
| `ProgressBar` | Takes `value` and `max`, calculates the percentage (clamped 0–100%). Tones: `brand`, `sun`. |
| `RobotIcon` | The LogicQuest robot ("Py"), used in the logo, hints, visualizer, 404 and error pages. |
| `BackButton` | Goes back to the previous page (`router.back()`); falls back to a given page when there is no history (e.g. a link opened in a new tab). Client component. |
| `Skeleton`, `SkeletonText`, `SkeletonPage` | Pulsing grey placeholders used to build the loading screens. `SkeletonPage` also tells screen readers the page is loading. |

### `components/layout` — app shell
| Component | Purpose |
|---|---|
| `TopBar` | Logo (links to `/`), XP and streak. Sticky at the top; compact on phones. |
| `BottomNav` | Home / Map / Practice / Badges / Me. **Bottom bar on phones, left sidebar on desktop.** Highlights the current page. Client component (reads the current URL). |

### `components/map` — world map
| Component | Purpose |
|---|---|
| `WorldHeader` | "World 2 · Loops", level, progress bar, "solve N to open the next level" |
| `LevelPath` | Places the question circles along a sine-wave path and draws the connecting lines (SVG): solid into open questions, dotted into locked ones |
| `PathNode` | One circle: done (blue ✓ + stars), current (big pink ▶), locked (cream 🔒, not clickable) |
| `NodeLabel` | Label beside the current circle; picks the side with more space |
| `CurrentQuestionCard` | "Up next" card with **Start challenge**. Used on the map (desktop) and the dashboard; optional `from` prop sets the challenge's back button. |

### `components/challenge` — challenge page
| Component | Purpose |
|---|---|
| `ChallengeHeader` | Back button (← Map / ← Practice / ← Dashboard, from the `back` prop), breadcrumb (World · Level · Question), XP, streak |
| `ProblemPanel` | Title, description, examples table, rules, "Watch an example" *(not wired yet)* |
| `ChallengeWorkspace` | **Holds the page's state** — run result, submission result, running/submitting flags, hints used — and connects the panels below |
| `EditorPanel` | Run / Submit buttons, Monaco editor, input box. Both buttons are disabled while either is busy. |
| `CodeEditor` | Monaco editor wrapper (Python, 4-space indent, custom dark theme) |
| `RunOutputPanel` | Output of **Run**: printed output, errors in red, "printed nothing", and a **Sample output** badge while results are mocked |
| `TestResultsPanel` | "2 / 5 PASSED", ✓/✗ boxes, details of the first visible failure; **See my code run** when tests fail, **Claim reward** when all pass |
| `HintPanel` | Py's hints, revealed one at a time; each costs XP. **Teach me** is disabled (AI Tutor, future). |

### `components/visualizer` — "See my code run"
| Component | Purpose |
|---|---|
| `Visualizer` | **Holds the current step** and connects the panels below |
| `CodePanel` | Read-only code with the current line highlighted (NOW); ligatures off so `==` shows as two characters |
| `StepExplanation` | Py's explanation of the current step |
| `VariablesPanel` | Variables as digit boxes; marks the one that CHANGED and shows its previous value |
| `CheckAndOutput` | The condition being tested (True/False) and the program output vs expected; CORRECT/WRONG on the last step |
| `StepControls` | Back / Next / segmented progress bar (click to jump) / Restart |

### `components/practice` — practice page
| Component | Purpose |
|---|---|
| `PracticeList` | Topic filter chips, "Hide solved" checkbox, grid of challenge cards (topic, difficulty, XP, solved). Client component. Links add `?from=practice`. |

### `lib` — helpers and game rules
| File | Purpose |
|---|---|
| `cn.ts` | Combine Tailwind classes safely |
| `path.ts` | Map path maths: `x = centre + sin(index × waveSpeed) × amplitude`, `y = index × rowHeight + rowHeight / 2` |
| `rewards.ts` | XP and stars: each hint costs `round(XP × 10%)`; stars = 3 − hints (minimum 1); the penalty never exceeds the challenge's XP |
| `levels.ts` | Levels: 200 XP per level; `getLevelInfo(xp)` returns level, XP into the level and XP to the next |

---

## Design system

Design tokens are defined once in `src/app/globals.css` (`@theme`) and become Tailwind classes automatically.

| Token | Class examples | Used for |
|---|---|---|
| `--color-ink` `#111111` | `text-ink`, `border-ink` | Text, borders, shadows |
| `--color-paper` `#ffffff` | `bg-paper` | Cards |
| `--color-sun` `#ffd84d` | `bg-sun` | Background, highlights, active nav item |
| `--color-brand` `#3d5afe` | `bg-brand` | Blue buttons, XP card |
| `--color-hot` `#ff6b9a` | `bg-hot` | Submit, current level, earned badges |
| `--color-cream`, `--color-brand-soft`, `--color-success`, `--color-danger`, `--color-editor` | | Tracks and locked items, hint panel, pass/fail, code editor |
| `--shadow-hard` / `--shadow-hard-sm` | `shadow-hard` | Hard offset shadows |
| `--radius-card` | `rounded-card` | Card corners |
| `bg-dots` (custom utility) | `bg-dots` | Yellow dotted page background |

**Fonts:** Space Grotesk (UI) and JetBrains Mono (code), loaded with `next/font`. The Monaco editor uses Consolas/monospace for accurate cursor positioning.

**Responsive:** mobile-first. Unprefixed classes = phones; `sm:` 640px+, `md:` 768px+ (sidebar navigation appears), `lg:` 1024px+ (two-column layouts). Layouts checked at 360px, 375px and 440px widths.

**Accessibility basics in place:** icon-only controls have `aria-label`s, decorative icons are `aria-hidden`, changing content (hints, step explanations, run output) uses `aria-live`, the current nav item and step use `aria-current`, filter chips use `aria-pressed`, and links/buttons show a focus ring for keyboard users.

---

## Data and types (the backend contract)

The files in `src/types/` describe **exactly what data the screens need**. The backend should return JSON in these shapes.

| File | Types | Used by |
|---|---|---|
| `types/game.ts` | `User`, `World`, `Level`, `MapNode`, `NodeStatus`, `Stars`, `Achievement` | TopBar, map, dashboard, badges, profile |
| `types/challenge.ts` | `Challenge`, `Example`, `Hint`, `TestResult`, `SubmissionResult`, `RunResult`, `Difficulty`, `ChallengeSummary` | Challenge page, practice list |
| `types/trace.ts` | `ExecutionTrace`, `TraceStep` | Visualizer |

**Design decisions worth knowing**
- **Hidden tests stay on the server.** `Challenge` has no test cases. The frontend only receives results, and hidden tests return only `passed` (no input or expected output), so students can't read answers in DevTools.
- **Lists use a summary type.** `ChallengeSummary` (id, title, topic, difficulty, XP, solved) is enough for lists; the full `Challenge` is only loaded when a student opens one.
- **Run returns two streams.** `RunResult` has `stdout` (printed output) and `stderr` (errors), shown separately.
- **Derived values are calculated, not stored** — e.g. "2 of 10 done", "2 / 5 passed", total stars, whether a badge is earned (from `earnedOn`), and a variable's previous value.
- **Dates are ISO strings** (`"2026-12-07"`). They sort correctly as text and are formatted for display on the page.
- **Naming:** the frontend uses `camelCase` (`streakDays`). If the API uses `snake_case` (`streak_days`), we'll convert in one place in the API layer.
- **One source for the level:** `User` has a `level` field, and the frontend also calculates the level from XP (`lib/levels.ts`). The team should agree which one is the truth.

### Mock data (`src/data/`)
| File | Contains | Replace with |
|---|---|---|
| `mock-game.ts` | `mockUser`, `mockWorlds`, `findMapNode()`, `mockAchievements` | User, map and badges APIs |
| `mock-challenges.ts` | `mockChallenges`, `getMockChallenge()`, `mockSubmissionResult`, `mockPassingResult`, `mockRun()`, `mockPracticeList` | Challenge, run, submission and practice-list APIs |
| `mock-trace.ts` | `mockTrace`, `getMockTrace()` | Code Visualizer API |

### Temporary mock behaviour (remove when the backend is connected)
- **Run** (`mockRun`) does not execute Python. It returns a fake output and marks it `isSample: true`, which shows a **Sample output** badge.
- **Submit** waits 0.8 s and returns all-passed only if the code contains the word `original`; otherwise 2 / 5.
- Both rules are marked `TEMPORARY` in `ChallengeWorkspace.tsx` and `mock-challenges.ts`.

---

## Backend integration plan

| Team module | What the frontend needs | Where it plugs in today |
|---|---|---|
| **Backend (FastAPI)** | API endpoints for everything below | New `src/lib/api.ts` replaces the files in `src/data/` |
| **Database (Supabase)** | Users, worlds, levels, challenges, practice list, badges, progress | `mockUser`, `mockWorlds`, `getMockChallenge()`, `mockPracticeList`, `mockAchievements` |
| **Python Execution Engine** | **Run:** code + input → `stdout`/`stderr`. **Submit:** code → pass/fail per test | `handleRun` and `handleSubmit` in `ChallengeWorkspace.tsx` (currently `mockRun()` and the `original` rule) |
| **Code Visualizer** | Execution trace in the `ExecutionTrace` shape | `getMockTrace()` |
| **Gamification Service** | XP, stars, levels, streaks, badges (calculated server-side) | `calculateReward()` in `lib/rewards.ts`, `getLevelInfo()` in `lib/levels.ts`, hard-coded streak and badge on the Solved page |
| **AI Tutor** *(future)* | Hints and explanations | Disabled **Teach me** button in `HintPanel.tsx` |

**Still to build for integration:**
- API client (`src/lib/api.ts`) and an environment variable for the backend URL
- Login / authentication and saving progress
- Agreement with the backend team on field names (camelCase vs snake_case) and CORS
- Decision with the TL: should **Run** use the backend engine, or run in the browser (e.g. with Pyodide)? **Submit** must always go through the backend.

---

## Progress

**Done**
- [x] Project setup (Next.js, TypeScript, Tailwind)
- [x] Design tokens, fonts, reusable UI components
- [x] Types and mock data
- [x] Responsive app shell (TopBar, bottom bar on phones / sidebar on desktop, Home tab)
- [x] Dashboard
- [x] World map with winding path, connecting lines and current-question label
- [x] Challenge page: problem panel, Monaco editor, Run output panel, Submit, test results, hints
- [x] Context-aware back button on the challenge page (`?from=`)
- [x] Step-by-step code visualizer
- [x] Reward rules and "Solved!" screen
- [x] Practice, Badges and Me pages
- [x] 404 page with smart back button, error screen, page-specific loading skeletons

**To do**
- [ ] Connect to backend APIs (see the plan above)
- [ ] Login / authentication
- [ ] Content for more challenges (only Palindrome has full mock data)
- [ ] Keep code and hints when the challenge page is refreshed
- [ ] Wire up "Watch an example" and "See a clean solution"
- [ ] Carry `?from=` through the visualizer and Solved pages
- [ ] Visualizer keyboard shortcuts and auto-play
- [ ] Error screen inside `(main)` that keeps the navigation visible
- [ ] Check loading skeletons once real data makes pages slow
- [ ] Test on real phones
- [ ] Accessibility and Lighthouse review

---

## Notes and known issues

- **Monaco loads from a CDN.** `@monaco-editor/react` downloads the editor from jsDelivr when the page opens, so the editor needs an internet connection. It can be bundled locally later if needed.
- **`ERR Canceled` in the console** comes from Monaco cancelling background tasks. It's harmless. Hide it in DevTools by filtering with `-Canceled`.
- **`overrides` in `package.json`:** forces a patched `dompurify` version (a dependency of Monaco) to fix a security advisory. Remove it once Monaco updates its own dependency.
- **`suppressHydrationWarning` on `<body>`:** browser extensions like Grammarly add attributes to `<body>` and trigger a React warning. This only affects that one element's attributes.
- **OneDrive:** if the project lives in a OneDrive folder, hot reload can miss changes. Fix with a hard refresh (`Ctrl + Shift + R`), or delete the `.next` folder and restart. Working outside OneDrive avoids this.
- **Loading skeletons in dev mode:** with mock data, pages load almost instantly, so skeletons rarely show. Dev mode compiles pages on first visit and doesn't prefetch, so skeletons can look different there than in production.
- **Phone testing in Chrome DevTools:** if the bars start moving when scrolling, the page is zoomed (check with `window.visualViewport.scale` in the Console). Turn phone mode on first, then reload with `Ctrl + Shift + R`. Avoid Ctrl + scroll and Shift + drag in phone mode.
- **Real-phone testing:** opening the dev server from a phone on the same Wi-Fi needs port 3000 allowed through Windows Firewall. Not set up yet.

---

## Git workflow

- Work happens on the **`feature/frontend`** branch. Ask the TL which branch pull requests should target (`develop` or `main`).
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/): `feat(frontend): ...` for features, `fix(frontend): ...` for bug fixes, `chore(frontend): ...` for setup and maintenance, `docs(frontend): ...` for documentation.
- Mark temporary test code with `// TEST ONLY`, and search for it (`Ctrl + Shift + F`) before committing.

### Before you commit
1. `npm run lint` — no errors or warnings
2. `npm run build` — compiles with no errors
3. Search the project for `TEST ONLY` — nothing found
4. `git diff` — only the changes you meant to make


---

## Author

**Rishi Kesavan** — Frontend Developer, LogicQuest

- Team: [Cluster-5](https://github.com/Cluster-5)
- Role: Frontend (Next.js, TypeScript, Tailwind CSS)
- GitHub: [rishikesavan-data](https://github.com/rishikesavan-data)
- LinkedIn: [Rishi Kesavan R](https://www.linkedin.com/in/rishikesavan-data/)
- Email: rishikesavan.data@gmail.com

Built as part of the LogicQuest team project, alongside the backend, database, Python execution engine, code visualizer and gamification modules developed by the rest of the team.