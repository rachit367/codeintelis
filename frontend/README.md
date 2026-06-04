# CodeIntelis Frontend

React-based web application for the CodeIntelis enterprise codebase analysis and migration platform.

## Tech Stack

| Technology | Purpose |
|------------|---------|
| React 18 | UI framework |
| Vite 6 | Build tool & dev server |
| React Router v6 | Client-side routing |
| Three.js + React Three Fiber | 3D dependency visualization |
| ReactFlow + Dagre | Architecture & data flow diagrams |
| Mermaid | Diagram rendering |
| React Syntax Highlighter | Code display |
| html2pdf.js | PDF report export |
| Marked | Markdown rendering |

## Getting Started

### Prerequisites

- Node.js 18+
- npm

### Installation

```bash
npm install
```

### Development

```bash
npm run dev
```

The dev server starts at **http://localhost:5173** with an API proxy forwarding `/api` requests to `http://localhost:8000`.

### Production Build

```bash
npm run build
npm run preview
```

## Project Structure

```
src/
├── main.jsx                        # App entry point
├── App.jsx                         # Router setup & route definitions
├── styles/
│   ├── tokens.css                  # Design system tokens (colors, fonts, spacing)
│   └── global.css                  # Global styles
├── services/
│   └── api.js                      # API client (axios-style, JWT bearer auth)
├── components/
│   ├── layout/                     # AppShell, Sidebar, TopHeader, PageWrapper
│   ├── pages/                      # Page-level route components
│   ├── ui/                         # Reusable components (Button, Card, Badge, Spinner, etc.)
│   ├── auth/                       # AuthPage (login/register)
│   ├── AnalysisReport.jsx          # Code analysis visualization
│   ├── MigrationReport.jsx         # Migration plan visualization
│   ├── DependencyGalaxy.jsx        # 3D interactive dependency graph (Three.js)
│   ├── DataFlowDiagram.jsx         # Data flow diagrams
│   ├── CloudArchitectureDiagram.jsx# Cloud architecture visualization
│   ├── AzureArchitectureDiagram.jsx# Azure-specific architecture diagrams
│   ├── CodeExplanationModal.jsx    # LLM-powered code entity explanations
│   └── architectureData.js         # Dynamic pipeline generator for ReactFlow
└── *.module.css                    # CSS Modules for component styling
```

## Routes

| Path | Page | Description |
|------|------|-------------|
| `/` | Home | Landing page / dashboard |
| `/assess` | Assess | Upload & manage projects |
| `/reports` | Reports | Browse analysis reports |
| `/migrate` | Migrate | View migration plans |
| `/projects/:id/report` | Analysis Detail | Full analysis report for a project |
| `/projects/:id/migrate` | Migration Selector | Choose migration strategy |
| `/projects/:id/migration-report` | Migration Report | Migration plan visualization |

## Design System

The app uses a custom design system defined in `src/styles/tokens.css`:

- **Colors**: Deep navy surfaces, electric blue primary, teal secondary, deep violet tertiary
- **Fonts**: Sora (headlines), IBM Plex Sans (body), IBM Plex Mono (code)
- **Themes**: Light and dark modes via `data-theme` attribute

## API Integration

The frontend communicates with the backend via `/api` endpoints. Authentication uses JWT tokens stored in local storage. See `src/services/api.js` for the full API client.

Key API flows:
1. **Auth** - Register/login, OAuth (Google/GitHub), token refresh
2. **Projects** - Upload ZIP, list projects, get details
3. **Analysis** - Trigger analysis, fetch reports, dependency graphs, entity explanations
4. **Migration** - Trigger migration planning, view migration reports
5. **Reports** - PDF report generation