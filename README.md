# 🌊 FlowyML Notebook

<p align="center">
  <img src="assets/logo.png" width="350" alt="FlowyML Notebook Logo"/>
  <br>
  <em>The Reactive Notebook That Ships to Production</em>
  <br>
  <br>
  <a href="https://github.com/UnicoLab/flowyml-notebook/actions/workflows/UTESTS.yml"><img src="https://github.com/UnicoLab/flowyml-notebook/actions/workflows/UTESTS.yml/badge.svg" alt="Tests"></a>
  <a href="https://pypi.org/project/flowyml-notebook/"><img src="https://img.shields.io/pypi/v/flowyml-notebook" alt="PyPI Version"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10+-blue.svg" alt="Python 3.10+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-blue.svg" alt="License"></a>
  <a href="https://unicolab.ai"><img src="https://img.shields.io/badge/UnicoLab-ai-red.svg" alt="UnicoLab"></a>
</p>

---

**FlowyML Notebook** is a **reactive, DAG-powered** notebook environment that replaces Jupyter for production ML workflows. Write pure Python cells, get **automatic dependency tracking**, and ship directly to pipelines, dashboards, and apps — without changing a single line of code.

<p align="center">
  <img src="docs/screenshots/notebook.png" alt="FlowyML Notebook — Full Editor View" width="100%"/>
  <br>
  <em>Reactive notebook editor with code cells, variable explorer, and full toolbar</em>
</p>

---

## 🚀 Why FlowyML Notebook?

| Feature | Jupyter | Deepnote | Marimo | **FlowyML Notebook** |
|---------|:-------:|:--------:|:------:|:--------------------:|
| **Reactive DAG Execution** | ❌ | ❌ | ✅ | ✅ |
| **Pure `.py` File Storage** | ❌ | ❌ | ✅ | ✅ |
| **Git-Native Collaboration** | ❌ | ⚠️ Cloud | ❌ | ✅ GitHub |
| **Pipeline Integration** | ❌ | ❌ | ❌ | ✅ FlowyML |
| **Reusable Recipes** | ❌ | ❌ | ❌ | ✅ |
| **One-Click Deploy** | ❌ | ⚠️ Cloud | ❌ | ✅ |
| **SQL First-Class** | ❌ | ✅ | ✅ | ✅ |
| **AI Assistant** | ❌ | ✅ | ❌ | ✅ |
| **Rich Data Explorer** | ❌ | ✅ | ✅ | ✅ |
| **App Mode** | ❌ | ❌ | ✅ | ✅ |
| **Self-Hosted** | ✅ | ❌ | ✅ | ✅ |
| **SmartPrep Advisor** | ❌ | ❌ | ❌ | ✅ |
| **Algorithm Matchmaker** | ❌ | ❌ | ❌ | ✅ |
| **Interactive Dashboards** | ❌ | ❌ | ❌ | ✅ |
| **Analysis Patterns** | ❌ | ❌ | ❌ | ✅ |
| **Keras Ecosystem** | ❌ | ❌ | ❌ | ✅ UnicoLab |

---

## ⚡ Quick Start

```bash
# Install the core package
pip install flowyml-notebook

# Or install with all ML & AI extensions
pip install "flowyml-notebook[all]"

# Or install with Keras ecosystem (KDP + KerasFactory + MLPotion)
pip install "flowyml-notebook[keras]"
```

```bash
fml-notebook dev    # 🔥 Hot-reload development mode
fml-notebook start  # 🚀 Production build
```

> **💡 Short alias**: You can also use `fmln` instead of `fml-notebook` — it's the same CLI:
> ```bash
> fmln dev     # same as fml-notebook dev
> fmln start   # same as fml-notebook start
> ```
> You can also import the package with `import fmln` as a shorthand for `import flowyml_notebook`.

The browser opens automatically. You're ready to build.

---

## Open a notebook in VS Code

Install **FlowyML Studio** from an SDK release that includes the extension, then right-click a percent-format `.py` notebook and choose **Open as FlowyML Notebook**. Select the Python environment that contains `flowyml-notebook`. You can edit Python, Markdown and SQL cells, run a cell and its dependents, and inspect the notebook DAG. Both editors use the same Python source file. [VS Code extension and installation guide](https://github.com/UnicoLab/FlowyML/tree/main/extensions/vscode)

## 🌟 Features

### 📊 Rich Data Exploration

Every DataFrame gets **automatic profiling** — statistics, distributions, correlations, quality checks, and ML-ready insights. No extra code needed.

<p align="center">
  <img src="docs/screenshots/pandas-display.png" alt="Data Exploration — Statistics" width="100%"/>
  <br>
  <em>Automatic DataFrame profiling with column statistics, type detection, and memory impact</em>
</p>

<p align="center">
  <img src="docs/screenshots/pandas-display2.png" alt="Data Exploration — Charts" width="100%"/>
  <br>
  <em>Interactive charts for every column — histograms, bar charts, and distribution analysis</em>
</p>

<p align="center">
  <img src="docs/screenshots/pangas-display3.png" alt="Data Exploration — Correlations" width="100%"/>
  <br>
  <em>Pearson correlation matrix with color-coded heatmap for quick feature analysis</em>
</p>

<p align="center">
  <img src="docs/screenshots/recommendations.png" alt="ML Insights — Recommendations" width="100%"/>
  <br>
  <em>Automated ML insights: outlier detection, scaling recommendations, and target variable suggestions</em>
</p>

---

The file picker opens notebooks in the directory where you started the server, or alongside the notebook you opened at startup. Set `FMLN_WORKSPACE_DIR` to choose another workspace.

### 🔄 Reactive DAG Engine

The DAG labels each Python connection with the variable that flows between its cells. If one cell loads `rows`, another updates `rows`, and a third counts them, the count depends on the update. Moving a cell changes which value its readers see.

**Run All** executes each cell once, including SQL cells. Editing Python marks the cell and its affected readers as stale. Use the stale-cell button to recompute them together. When an edit needs a value that was overwritten in the kernel, the notebook reruns its producer first. The notebook bundles the Python, SQL, and Markdown editors so you can edit and run locally while offline.

<p align="center">
  <img src="docs/screenshots/dag.png" alt="Pipeline DAG View" width="60%"/>
  <br>
  <em>Visual dependency graph showing data flow: imports → data_generation → analysis → exploration → summary</em>
</p>

---

### 🦄 UnicoLab Keras Ecosystem

Native integration with the **UnicoLab ML ecosystem** — [KDP](https://github.com/UnicoLab/keras-data-processor), [KerasFactory](https://github.com/UnicoLab/KerasFactory), and [MLPotion](https://github.com/UnicoLab/MLPotion). All packages are optional and auto-detected.

| Package | What It Does | Integration Point |
|---------|-------------|-------------------|
| **KDP** | Keras preprocessing layers with distribution-aware encoding | SmartPrep Advisor |
| **KerasFactory** | 38+ reusable Keras layers and production-ready model architectures | Algorithm Matchmaker |
| **MLPotion** | Managed training pipelines with type-safe configuration | Algorithm Matchmaker |

When all three are installed, the **Algorithm Matchmaker** surfaces a flagship end-to-end pipeline: **KDP → KerasFactory → MLPotion** — preprocessing, model building, and training in a single deployable Keras model.

```bash
# Install the full ecosystem
pip install "flowyml-notebook[keras]"
```

**4 new builtin recipes** are also included: KDP Smart Preprocessing, KerasFactory Quick Model, MLPotion Training Pipeline, and the UnicoLab End-to-End Pipeline.

---

### 🧾 Recipes — Reusable Code Templates

Stop rewriting boilerplate. **43 built-in recipes** across Core, Assets, Parallel, Observability, Evals, Data, ML, Visualization, and **Ecosystem** categories. Drag into your notebook or click to insert.

<p align="center">
  <img src="docs/screenshots/recipies.png" alt="Recipes Panel" width="60%"/>
  <br>
  <em>Searchable recipe library with FlowyML Step, Pipeline, Conditional Branching, and more</em>
</p>

---

### 💬 Comments & Review

Collaborate directly in the notebook with **inline comments** and a review panel. Add notebook-level or cell-level annotations for team discussions.

<p align="center">
  <img src="docs/screenshots/comments.png" alt="Comments Panel" width="100%"/>
  <br>
  <em>Comments panel with threaded discussions, resolve/reply actions, and scatter plot output</em>
</p>

---

### 📄 Reports — One-Click Export

Generate beautiful **HTML or PDF reports** from your notebook. Optionally include source code cells alongside outputs. Preview in browser, then download.

<p align="center">
  <img src="docs/screenshots/reports.png" alt="Generate Report Dialog" width="50%"/>
  <br>
  <em>Report generation with HTML/PDF format selection, code inclusion toggle, and instant preview</em>
</p>

---

### 🌐 Publish as App

Turn any notebook into an **interactive web application** with one click. Choose layout (Linear, Grid, Tabs, Sidebar, Dashboard), theme, and cell visibility.

<p align="center">
  <img src="docs/screenshots/apps.png" alt="Publish as App Dialog" width="50%"/>
  <br>
  <em>Publish dialog with layout options, dark/light/auto theme, source code toggle, and per-cell visibility</em>
</p>

---

### 🚀 Production — Pipelines, Deploy & Assets

Ship notebooks directly to production. **Promote to pipeline**, deploy as API/Docker/Batch, track kernel assets (DataFrames, models), and connect to FlowyML infrastructure.

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/pipelines.png" alt="Pipelines Panel" width="100%"/>
      <br>
      <em>Pipeline promotion with quick actions and @step decorators</em>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/deploy.png" alt="Deploy Panel" width="100%"/>
      <br>
      <em>Deploy as API, Docker Container, or Batch Pipeline with infrastructure stacks</em>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/screenshots/assets.png" alt="Assets Panel" width="50%"/>
  <br>
  <em>Kernel assets: tracked DataFrames with size, shape, and type metadata</em>
</p>

---

### 🤝 Git & Version Control

Full **GitHub integration** as the collaboration backend. Link a repository, branch, commit, and push — all from the notebook sidebar. No proprietary cloud needed.

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/github.png" alt="GitHub Integration" width="100%"/>
      <br>
      <em>Connect GitHub repository for team collaboration and versioning</em>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/snapshots.png" alt="History & Snapshots" width="100%"/>
      <br>
      <em>Save and browse notebook snapshots with cell-level diffs</em>
    </td>
  </tr>
</table>

---

### ⚙️ Environment & FlowyML Connection

Run **standalone** (Local Mode) or connect to a **FlowyML server** (Remote Mode) for experiment tracking, pipeline export, and deployment. Full runtime details at a glance.

<p align="center">
  <img src="docs/screenshots/flowy-connection.png" alt="Environment Panel" width="50%"/>
  <br>
  <em>Environment panel: Local/Remote connection, runtime info (Python 3.12, IPython, Reactive DAG engine)</em>
</p>

---

## 🛠️ CLI Reference

| Command | Description |
|---------|-------------|
| `fml-notebook dev` | 🔥 Launch with Vite hot reload |
| `fml-notebook start` | 🚀 Launch with production build |
| `fml-notebook run <file>` | ▶️ Execute a notebook headlessly |
| `fml-notebook export <file>` | 📦 Export as pipeline/HTML/PDF/Docker |
| `fml-notebook app <file>` | 🌐 Deploy as interactive web app |
| `fml-notebook list --server <URL>` | 📚 List notebooks on a server |
| `fml-notebook convert <file>` | 🔄 Convert between `.ipynb` ↔ `.py` |
| `fml-notebook diff <a> <b>` | 📝 Compare two notebooks |

> All commands also work with the short alias: `fmln dev`, `fmln start`, etc.

---

## 🔬 Killer Features

FlowyML Notebook ships with **13 built-in analysis tools** — a full data science toolkit embedded directly in the notebook. No extra installs, no configuration.

### ⚡ Performance Tools

| Tool | What It Does |
|------|-------------|
| **Cell Profiler** | CPU time, wall time, memory delta, peak memory, and hot function detection for any cell |
| **Cell Benchmark** | Statistical timing (mean, median, std, min, max) with regression detection across runs |

### 📊 Data Quality

| Tool | What It Does |
|------|-------------|
| **Data Validator** | Automatic DataFrame quality scoring — null detection, duplicate analysis, column-level diagnostics |
| **Data Lineage** | Track how DataFrames transform across cells — row/column changes, dtype mutations, null diffs |

### 🔍 Code Intelligence

| Tool | What It Does |
|------|-------------|
| **Code Analyzer** | Smart linting for data science — pandas anti-patterns, security checks, naming conventions, auto-fix |
| **Cell Dependencies** | AST-based dependency graph between cells — topological sort, stale detection, optimal execution order |
| **Notebook Search** | Full-text search with fuzzy/regex matching, find & replace, variable/function finder, duplicate detection |

### 📝 Productivity

| Tool | What It Does |
|------|-------------|
| **Snippets Library** | 35 built-in code snippets across 8 categories — Data Loading, EDA, Modeling, Visualization, and more |
| **Execution History** | Time-travel debugging — inspect past outputs, compare runs, track performance trends |
| **Environment Manager** | Full environment snapshot, in-notebook package install/uninstall, requirements.txt export |

### 🔄 Interoperability

| Tool | What It Does |
|------|-------------|
| **Jupyter Import/Export** | Seamless `.ipynb` ↔ `.py` conversion with full output/metadata preservation |
| **Notebook Diff** | Cell-level diff between notebooks with added/removed/modified detection |
| **Package Installer** | pip-compatible package management without leaving the notebook |

---

## 📚 Documentation

Visit **[FlowyML Notebook Docs](https://unicolab.github.io/flowyml-notebook/latest/)** for the complete guide:

- **[Getting Started](https://unicolab.github.io/flowyml-notebook/latest/getting-started)** — Install, launch, configure
- **[Features](https://unicolab.github.io/flowyml-notebook/latest/features)** — Complete feature inventory
- **[Architecture](https://unicolab.github.io/flowyml-notebook/latest/architecture)** — Reactive DAG engine internals
- **[Recipes](https://unicolab.github.io/flowyml-notebook/latest/recipes)** — Reusable cell templates
- **[Collaboration](https://unicolab.github.io/flowyml-notebook/latest/collaboration)** — GitHub-based team workflows
- **[Integration](https://unicolab.github.io/flowyml-notebook/latest/integration)** — FlowyML instance connections
- **[Ecosystem](https://unicolab.github.io/flowyml-notebook/latest/ecosystem)** — UnicoLab Keras ecosystem (KDP, KerasFactory, MLPotion)
- **[Data Exploration](https://unicolab.github.io/flowyml-notebook/latest/exploration)** — Rich DataFrame profiling
- **[API Reference](https://unicolab.github.io/flowyml-notebook/latest/api)** — CLI & Python API docs

---

## 🛠️ Development

```bash
git clone https://github.com/UnicoLab/flowyml-notebook.git
cd flowyml-notebook
make setup
make dev
```

| Target | Description |
|--------|-------------|
| `make setup` | 🔧 Install Python package + frontend deps |
| `make dev` | 🔥 Launch dev mode with hot reload |
| `make test` | 🧪 Run all tests |
| `make lint` | 🔍 Run Ruff linter |
| `make format` | ✨ Auto-format code |
| `make docs` | 📖 Build MkDocs documentation |
| `make docs-serve` | 👁️ Preview docs locally |
| `make pre-commit` | 🔒 Run pre-commit checks |
| `make release-dry-run` | 🏷️ Dry-run semantic release |
| `make clean` | 🧹 Remove build artifacts |

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full contributor guide.

---

## 🤝 Community

- 📖 [Documentation](https://unicolab.github.io/flowyml-notebook/latest/)
- 🐛 [Bug Reports](https://github.com/UnicoLab/flowyml-notebook/issues)
- 💬 [Discussions](https://github.com/UnicoLab/flowyml-notebook/discussions)
- 📋 [Contributing Guide](CONTRIBUTING.md)
- 📜 [Changelog](CHANGELOG.md)
- 🔒 [Security Policy](SECURITY.md)
- 📝 [Code of Conduct](CODE_OF_CONDUCT.md)

---

## 📄 License

Licensed under the [Apache License 2.0](LICENSE).

<p align="center">
  <strong>Built with ❤️ by <a href="https://unicolab.ai">UnicoLab</a></strong>
</p>
