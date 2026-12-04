import React, { useState, useCallback, useEffect } from 'react';
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels';
import { useNotebook } from './hooks/useNotebook';
import NotebookHeader from './components/NotebookHeader';
import CellList from './components/CellList';
import Sidebar from './components/Sidebar';
import StatusBar from './components/StatusBar';
import AIPanel from './components/AIPanel';
import FlowyMLPanel from './components/FlowyMLPanel';
import CommandPalette from './components/CommandPalette';
import PipelineDAG from './components/PipelineDAG';
import CommentsPanel from './components/CommentsPanel';
import ReportGenerator from './components/ReportGenerator';
import AppPublisher from './components/AppPublisher';
import AnalysisPatternsPanel from './components/AnalysisPatternsPanel';
import PipelineWizard from './components/PipelineWizard';
import ToolsPanel from './components/ToolsPanel';
import SaveAsDialog from './components/SaveAsDialog';
import OpenFileDialog from './components/OpenFileDialog';
import { FLOWYML_SNIPPETS } from './data/flowymlSnippets';
import { wrapInStep } from './data/flowymlSnippets';
import { useFlowyMLAvailability } from './hooks/useFlowyMLAvailability';

export default function App() {
  const notebook = useNotebook();
  const { flowymlAvailable } = useFlowyMLAvailability();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [rightPanel, setRightPanel] = useState(null);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [focusedCellId, setFocusedCellId] = useState(null);
  const [wizardOpen, setWizardOpen] = useState(false);
  const [saveAsOpen, setSaveAsOpen] = useState(false);
  const [openFileOpen, setOpenFileOpen] = useState(false);
  const [theme, setTheme] = useState(() => localStorage.getItem('fml-theme') || 'dark');

  // Apply theme to document
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('fml-theme', theme);
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme(t => t === 'dark' ? 'light' : 'dark');
  }, []);

  const handleAction = useCallback(async (action, payload) => {
    switch (action) {
      case 'execute-all': notebook.executeAll(); break;
      case 'export':
        try {
          const res = await fetch('/api/export', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
          });
          const data = await res.json();
          console.log('Export:', data);
        } catch (e) { console.error(e); }
        break;
      case 'promote':
        try {
          await fetch('/api/export', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ format: 'pipeline' }),
          });
        } catch (e) { console.error(e); }
        break;
      case 'deploy':
      case 'deploy-model':
        console.log('Deploy:', payload);
        break;
      case 'schedule':
        try {
          await fetch('/api/schedule', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
          });
        } catch (e) { console.error(e); }
        break;
    }
  }, [notebook]);

  const handleCommand = useCallback((cmd) => {
    switch (cmd) {
      case '__open_palette': setPaletteOpen(true); return;
      case 'run-all': notebook.executeAll(); break;
      case 'run-cell': if (focusedCellId) notebook.executeCell(focusedCellId); break;
      case 'reset-kernel': notebook.resetKernel(); break;
      case 'add-code': notebook.addCell('code'); break;
      case 'add-markdown': notebook.addCell('markdown'); break;
      case 'add-sql': notebook.addCell('sql'); break;
      case 'delete-cell': if (focusedCellId) notebook.deleteCell(focusedCellId); break;
      case 'save': notebook.saveNotebook(); break;
      case 'clear-all-outputs': notebook.clearAllOutputs(); break;
      case 'clear-cell-output': if (focusedCellId) notebook.clearCellOutput(focusedCellId); break;
      case 'export-pipeline': handleAction('export', { format: 'pipeline' }); break;
      case 'export-html': handleAction('export', { format: 'html' }); break;
      case 'promote': if (flowymlAvailable) handleAction('promote'); break;
      case 'deploy-model': if (flowymlAvailable) handleAction('deploy-model'); break;
      case 'schedule': if (flowymlAvailable) setRightPanel('flowyml'); break;
      case 'show-dag': setRightPanel(p => p === 'dag' ? null : 'dag'); break;
      case 'connect': break;
      case 'ai-assist': setRightPanel(p => p === 'ai' ? null : 'ai'); break;
      case 'comments': setRightPanel(p => p === 'comments' ? null : 'comments'); break;
      case 'report': setRightPanel(p => p === 'report' ? null : 'report'); break;
      case 'publish-app': setRightPanel(p => p === 'app' ? null : 'app'); break;
      case 'patterns': setRightPanel(p => p === 'patterns' ? null : 'patterns'); break;
      case 'tools': setRightPanel(p => p === 'tools' ? null : 'tools'); break;
      case 'find': break;
    }

    // FlowyML snippet insertion commands (only when FlowyML is installed)
    if (flowymlAvailable) {
      const snippetMap = {
        'insert-step': 'fml-step',
        'insert-pipeline': 'fml-pipeline',
        'insert-branch': 'fml-branch',
        'insert-context': 'fml-context',
        'insert-dataset': 'fml-dataset',
        'insert-model': 'fml-model',
        'insert-metrics': 'fml-metrics',
        'insert-parallel': 'fml-parallel',
        'insert-experiment': 'fml-experiment',
        'insert-registry': 'fml-registry',
      };
      if (snippetMap[cmd]) {
        const snippet = FLOWYML_SNIPPETS.find(s => s.id === snippetMap[cmd]);
        if (snippet) notebook.insertCellWithSource(snippet.source, snippet.name);
        return;
      }
      if (cmd === 'pipeline-wizard') {
        setWizardOpen(true);
        return;
      }
      if (cmd === 'wrap-in-step') {
        if (focusedCellId) {
          const cell = notebook.cells.find(c => c.id === focusedCellId);
          if (cell && cell.source) {
            const wrapped = wrapInStep(cell.source, cell.name);
            notebook.updateCell(focusedCellId, wrapped);
          }
        }
        return;
      }
    }
  }, [notebook, focusedCellId, flowymlAvailable, handleAction]);

  // Global keyboard shortcuts
  React.useEffect(() => {
    const handler = (e) => {
      // Cmd+S → Save
      if ((e.metaKey || e.ctrlKey) && !e.shiftKey && e.key === 's') {
        e.preventDefault();
        notebook.saveNotebook();
      }
      // Cmd+Shift+Enter → Run all
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === 'Enter') {
        e.preventDefault();
        notebook.executeAll();
      }
      // Shift+Enter → Execute focused cell and move to next (Jupyter-style)
      // Only when NOT inside Monaco editor (Monaco handles its own Shift+Enter)
      if (e.shiftKey && e.key === 'Enter' && !(e.metaKey || e.ctrlKey)) {
        const isInMonaco = e.target.closest('.monaco-editor');
        if (!isInMonaco && focusedCellId) {
          e.preventDefault();
          notebook.executeCell(focusedCellId);
          // Move focus to next cell
          const currentIndex = notebook.cells.findIndex(c => c.id === focusedCellId);
          if (currentIndex >= 0 && currentIndex < notebook.cells.length - 1) {
            const nextCell = notebook.cells[currentIndex + 1];
            setFocusedCellId(nextCell.id);
            const el = document.getElementById(`cell-${nextCell.id}`);
            if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
          }
        }
      }
      // Cmd+Shift+D → Toggle DAG
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === 'd') {
        e.preventDefault();
        setRightPanel(p => p === 'dag' ? null : 'dag');
      }
      // Cmd+Shift+Backspace → Clear all outputs
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === 'Backspace') {
        e.preventDefault();
        notebook.clearAllOutputs();
      }
      // Cmd+Shift+S → Save As
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === 's') {
        e.preventDefault();
        setSaveAsOpen(true);
      }
      // Cmd+O → Open File
      if ((e.metaKey || e.ctrlKey) && e.key === 'o') {
        e.preventDefault();
        setOpenFileOpen(true);
      }
      // Cmd+Z → Undo
      if ((e.metaKey || e.ctrlKey) && !e.shiftKey && e.key === 'z') {
        const isInMonaco = e.target.closest('.monaco-editor');
        if (!isInMonaco && notebook.undoStack?.length > 0) {
          e.preventDefault();
          notebook.undo();
        }
      }
      // Cmd+Shift+Z → Redo
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === 'z') {
        const isInMonaco = e.target.closest('.monaco-editor');
        if (!isInMonaco && notebook.redoStack?.length > 0) {
          e.preventDefault();
          notebook.redo();
        }
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [notebook, focusedCellId]);

  const scrollToCell = useCallback((cellId) => {
    setFocusedCellId(cellId);
    const el = document.getElementById(`cell-${cellId}`);
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }, []);

  // File open handler for the file browser (Issue #5)
  const handleFileOpen = useCallback((fileNode) => {
    if (!fileNode || fileNode.is_dir) return;
    const ext = fileNode.name.split('.').pop()?.toLowerCase();
    const path = fileNode.path;

    // Notebook files → load them
    const isNotebook = (ext === 'py') ||
      fileNode.name.endsWith('.fml.json') ||
      ext === 'ipynb';
    if (isNotebook) {
      fetch(`/api/load-file`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path }),
      }).then(r => r.ok ? r.json() : null)
        .then(state => { if (state) notebook.loadNotebookState(state); })
        .catch(console.error);
      return;
    }

    // CSV/TSV → load as DataFrame
    if (['csv', 'tsv'].includes(ext)) {
      const varName = fileNode.name.replace(/\.[^.]+$/, '').replace(/[^a-zA-Z0-9_]/g, '_').toLowerCase();
      const source = `import pandas as pd\n\n${varName} = pd.read_csv("${path}")\nprint(f"Loaded {len(${varName})} rows × {len(${varName}.columns)} columns")\n${varName}`;
      notebook.insertCellWithSource(source, `load_${varName}`);
      return;
    }

    // JSON → load and inspect
    if (ext === 'json') {
      const varName = fileNode.name.replace(/\.[^.]+$/, '').replace(/[^a-zA-Z0-9_]/g, '_').toLowerCase();
      const source = `import json\n\nwith open("${path}") as f:\n    ${varName} = json.load(f)\n\nprint(f"Loaded JSON: {type(${varName}).__name__}")\n${varName}`;
      notebook.insertCellWithSource(source, `load_${varName}`);
      return;
    }

    // Python files → import or read
    if (ext === 'py') {
      const source = `# Loaded from: ${path}\nwith open("${path}") as f:\n    print(f.read())`;
      notebook.insertCellWithSource(source, `view_${fileNode.name}`);
      return;
    }

    // Images → display
    if (['png', 'jpg', 'jpeg', 'svg', 'gif'].includes(ext)) {
      const source = `from IPython.display import Image, display\ndisplay(Image(filename="${path}"))`;
      notebook.insertCellWithSource(source, `show_${fileNode.name}`);
      return;
    }

    // Pickle / model files → load
    if (['pkl', 'pickle', 'joblib'].includes(ext)) {
      const varName = fileNode.name.replace(/\.[^.]+$/, '').replace(/[^a-zA-Z0-9_]/g, '_').toLowerCase();
      const loader = ext === 'joblib' ? 'joblib' : 'pickle';
      const source = `import ${loader}\n\nwith open("${path}", "rb") as f:\n    ${varName} = ${loader}.load(f)\n\nprint(f"Loaded: {type(${varName}).__name__}")\n${varName}`;
      notebook.insertCellWithSource(source, `load_${varName}`);
      return;
    }

    // Default → read as text
    const source = `with open("${path}") as f:\n    content = f.read()\nprint(content[:2000])`;
    notebook.insertCellWithSource(source, `view_${fileNode.name}`);
  }, [notebook]);

  // Pending reviews count for badge
  const pendingReviews = notebook.reviews.filter(r => r.status === 'pending').length;
  const openComments = notebook.comments.filter(c => !c.resolved).length;

  return (
    <div className="flex flex-col h-screen" style={{ background: 'var(--bg-primary)', color: 'var(--fg-primary)' }}>
      {/* Review Banner */}
      {pendingReviews > 0 && (
        <div style={{
          padding: '6px 16px', display: 'flex', alignItems: 'center', gap: 8,
          background: 'linear-gradient(135deg, rgba(59,130,246,0.12), rgba(139,92,246,0.12))',
          borderBottom: '1px solid rgba(59,130,246,0.2)',
          fontSize: 12,
        }}>
          <span style={{ fontWeight: 600, color: '#93c5fd' }}>📋 {pendingReviews} pending review{pendingReviews > 1 ? 's' : ''}</span>
          <span style={{ flex: 1 }} />
          {notebook.reviews.filter(r => r.status === 'pending').map(r => (
            <div key={r.id} style={{ display: 'flex', gap: 6 }}>
              <button
                onClick={() => notebook.updateReview(r.id, { status: 'approved' })}
                style={{
                  padding: '3px 10px', borderRadius: 6, fontSize: 10, fontWeight: 600,
                  background: 'rgba(34,197,94,0.15)', color: '#4ade80', border: 'none', cursor: 'pointer',
                }}
              >
                ✓ Approve
              </button>
              <button
                onClick={() => notebook.updateReview(r.id, { status: 'rejected' })}
                style={{
                  padding: '3px 10px', borderRadius: 6, fontSize: 10, fontWeight: 600,
                  background: 'rgba(239,68,68,0.15)', color: '#f87171', border: 'none', cursor: 'pointer',
                }}
              >
                ✗ Request Changes
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Header */}
      <NotebookHeader
        metadata={notebook.metadata}
        executing={notebook.executing}
        staleCellCount={notebook.staleCellIds?.length || 0}
        onRunAll={notebook.executeAll}
        onRunStale={notebook.runStaleCells}
        onSave={() => notebook.saveNotebook()}
        onSaveAs={() => setSaveAsOpen(true)}
        onOpenFile={() => setOpenFileOpen(true)}
        onResetKernel={notebook.resetKernel}
        onLoadDemo={notebook.loadDemo}
        onClearAllOutputs={notebook.clearAllOutputs}
        onRenameNotebook={notebook.renameNotebook}
        onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
        onToggleAI={() => setRightPanel(p => p === 'ai' ? null : 'ai')}
        onToggleFlowyML={flowymlAvailable ? (() => setRightPanel(p => p === 'flowyml' ? null : 'flowyml')) : undefined}
        onToggleDAG={() => setRightPanel(p => p === 'dag' ? null : 'dag')}
        onToggleComments={() => setRightPanel(p => p === 'comments' ? null : 'comments')}
        onToggleReport={() => setRightPanel(p => p === 'report' ? null : 'report')}
        onToggleApp={() => setRightPanel(p => p === 'app' ? null : 'app')}
        onTogglePatterns={() => setRightPanel(p => p === 'patterns' ? null : 'patterns')}
        onToggleTools={() => setRightPanel(p => p === 'tools' ? null : 'tools')}
        onOpenPalette={() => setPaletteOpen(true)}
        onRequestReview={notebook.requestReview}
        onUndo={notebook.undoStack?.length > 0 ? notebook.undo : null}
        onRedo={notebook.redoStack?.length > 0 ? notebook.redo : null}
        sidebarOpen={sidebarOpen}
        rightPanel={rightPanel}
        theme={theme}
        onToggleTheme={toggleTheme}
        userProfile={notebook.userProfile}
        commentCount={openComments}
      />

      {/* Main Content — Resizable Panels */}
      <PanelGroup direction="horizontal" autoSaveId="fml-layout" className="flex-1 overflow-hidden">
        {/* Left Sidebar */}
        {sidebarOpen && (
          <>
            <Panel
              id="sidebar"
              order={1}
              defaultSize={18}
              minSize={12}
              maxSize={35}
              collapsible
            >
              <Sidebar
                variables={notebook.variables}
                graph={notebook.graph}
                cells={notebook.cells}
                metadata={notebook.metadata}
                connected={notebook.connected}
                onInsertRecipe={notebook.insertRecipe}
                onOpenNotebook={notebook.loadNotebookState}
                onScrollToCell={scrollToCell}
                onFileOpen={handleFileOpen}
                onNotebookFileOpen={(node) => {
                  fetch(`/api/load-file`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ path: node.path }),
                  }).then(r => r.ok ? r.json() : null)
                    .then(state => { if (state) notebook.loadNotebookState(state); })
                    .catch(console.error);
                }}
                saveStatus={notebook.saveStatus}
              />
            </Panel>
            <PanelResizeHandle className="resize-handle-h" />
          </>
        )}

        {/* Cell Editor Area */}
        <Panel id="editor" order={2} minSize={30}>
          <CellList
            cells={notebook.cells}
            graph={notebook.graph}
            executing={notebook.executing}
            focusedCellId={focusedCellId}
            onFocusCell={setFocusedCellId}
            onUpdateCell={notebook.updateCell}
            onExecuteCell={notebook.executeCell}
            onDeleteCell={notebook.deleteCell}
            onAddCell={notebook.addCell}
            onClearOutput={notebook.clearCellOutput}
            onMoveCell={notebook.moveCell}
            onInsertSnippet={(source, name, index) => notebook.insertCellWithSource(source, name, 'code', index ?? null)}
            flowymlAvailable={flowymlAvailable}
            theme={theme}
          />
        </Panel>

        {/* Right Panel */}
        {rightPanel && (
          <>
            <PanelResizeHandle className="resize-handle-h" />
            <Panel
              id="right-panel"
              order={3}
              defaultSize={rightPanel === 'dag' ? 35 : 28}
              minSize={20}
              maxSize={55}
              collapsible
              style={{ overflow: 'hidden' }}
            >
              <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
              {rightPanel === 'ai' && (
                <AIPanel onClose={() => setRightPanel(null)} />
              )}
              {rightPanel === 'flowyml' && flowymlAvailable && (
                <FlowyMLPanel
                  onClose={() => setRightPanel(null)}
                  connected={notebook.connected}
                  onAction={handleAction}
                />
              )}
              {rightPanel === 'dag' && (
                <PipelineDAG
                  cells={notebook.cells}
                  graph={notebook.graph}
                  executing={notebook.executing}
                  onClose={() => setRightPanel(null)}
                  onCellClick={scrollToCell}
                  onExecuteCell={notebook.executeCell}
                  onExecuteAll={notebook.executeAll}
                  theme={theme}
                />
              )}
              {rightPanel === 'comments' && (
                <CommentsPanel
                  comments={notebook.comments}
                  cells={notebook.cells}
                  onAddComment={notebook.addComment}
                  onResolveComment={notebook.resolveComment}
                  onDeleteComment={notebook.deleteComment}
                  onReplyComment={notebook.replyToComment}
                  onReactComment={notebook.reactToComment}
                  onSyncComments={notebook.syncComments}
                  activeCellFilter={focusedCellId}
                  onClose={() => setRightPanel(null)}
                />
              )}
              {rightPanel === 'report' && (
                <ReportGenerator
                  onClose={() => setRightPanel(null)}
                  metadata={notebook.metadata}
                />
              )}
              {rightPanel === 'app' && (
                <AppPublisher
                  onClose={() => setRightPanel(null)}
                  cells={notebook.cells}
                  metadata={notebook.metadata}
                />
              )}
              {rightPanel === 'patterns' && (
                <AnalysisPatternsPanel
                  cells={notebook.cells}
                  onInsertCells={async (patternCells) => {
                    for (const cell of patternCells) {
                      await notebook.insertCellWithSource(cell.source, cell.name);
                    }
                  }}
                  onClose={() => setRightPanel(null)}
                />
              )}
              {rightPanel === 'tools' && (
                <ToolsPanel
                  onClose={() => setRightPanel(null)}
                  cells={notebook.cells}
                  variables={notebook.variables}
                  focusedCellId={focusedCellId}
                  onUpdateCell={notebook.updateCell}
                />
              )}
              </div>
            </Panel>
          </>
        )}
      </PanelGroup>

      {/* Status Bar */}
      <StatusBar
        executionError={notebook.executionError}
        sessionId={notebook.sessionId}
        connected={notebook.connected}
        cellCount={notebook.cells.length}
        executing={notebook.executing}
        variables={notebook.variables}
        saveStatus={notebook.saveStatus}
        lastSaved={notebook.lastSaved}
        dirty={notebook.dirty}
        kernelStatus={notebook.kernelStatus}
        kernelInfo={notebook.kernelInfo}
        currentFilePath={notebook.currentFilePath}
        onSwitchKernel={notebook.switchKernel}
        onRefreshKernels={notebook.refreshKernels}
      />

      {/* Command Palette */}
      <CommandPalette
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        onCommand={handleCommand}
        flowymlAvailable={flowymlAvailable}
      />

      {/* Pipeline Builder Wizard (FlowyML only) */}
      {flowymlAvailable && wizardOpen && (
        <PipelineWizard
          onClose={() => setWizardOpen(false)}
          onGenerateCells={async (cells) => {
            for (const cell of cells) {
              await notebook.insertCellWithSource(cell.source, cell.name);
            }
          }}
        />
      )}

      {/* Save As Dialog */}
      <SaveAsDialog
        open={saveAsOpen}
        onClose={() => setSaveAsOpen(false)}
        onSave={notebook.saveAs}
        currentName={notebook.metadata?.name || 'untitled'}
      />

      {/* Open File Dialog */}
      <OpenFileDialog
        open={openFileOpen}
        onClose={() => setOpenFileOpen(false)}
        onOpen={notebook.openFile}
        recentFiles={notebook.recentFiles}
      />
    </div>
  );
}
