/**
 * BrainDump Butler - Frontend Application
 * Supports: Note Creation, Clarification, Refine Chat, Browse
 */

const API_BASE = '/api';

// =============================================================================
// INTERNATIONALIZATION (i18n)
// =============================================================================
const i18n = {
    currentLang: localStorage.getItem('lang') || 'en',

    translations: {
        en: {
            // Tabs
            tab_create: 'New Note',

            // Create tab
            context_placeholder: 'Context (optional, e.g. meeting name)',
            note_placeholder: `Enter or paste your note...

Examples:
- Meeting with Team Alpha, topics: Q2 roadmap, new features
- Idea: Automatic backup for vault
- Today: Tasks completed, tomorrow sprint planning`,
            btn_process: 'Process & Save',

            // Questions
            questions_title: 'Questions',
            questions_info: 'Answer the questions for better structuring',
            btn_submit_answers: 'Submit Answers',
            btn_skip: 'Skip',
            select_option: '-- Select --',
            other_placeholder: 'Other...',
            answer_placeholder: 'Enter answer...',

            // Result
            result_title: 'Result',
            suggestions_title: 'Suggestions',
            no_tags: 'No tags',
            new_tags: 'New Tags:',
            potential_notes: 'Potential new notes:',

            // Refine tab
            refine_title: 'Interactive Refining',
            refine_desc: 'Let the AI assistant help you get more out of your notes.',
            mode_probe_desc: 'Deeper questions',
            mode_extract_desc: 'Action items & decisions',
            mode_improve_desc: 'Improvement suggestions',
            refine_placeholder: 'Paste the content of a note you want to refine here...',
            btn_start_session: 'Start Session',
            chat_placeholder: 'Your response...',
            btn_send: 'Send',
            btn_extract_all: 'Extract All',
            btn_end_session: 'End Session',
            extracted_data_title: 'Extracted Data',
            probing_questions: 'Questions to think about:',
            priority_high: '[important]',
            observations: 'Observations:',
            action_items: 'Action Items:',
            decisions: 'Decisions:',
            improvement_suggestions: 'Improvement suggestions:',
            no_more_info: 'No further information extracted.',

            // Templates tab
            templates_title: 'Note Templates',
            templates_desc: 'Manage and create templates for your notes',
            create_template_title: 'Create New Template',
            template_desc_placeholder: `Describe the template, e.g.:
- 1:1 meeting with employee
- Sprint retrospective
- Book notes with quotes
- Project kickoff meeting`,
            type_general: 'General',
            type_idea: 'Idea',
            type_project: 'Project',
            model_select_title: 'AI model for template generation',
            loading_models: 'Loading models...',
            btn_generate: 'Generate Template',
            generating: 'Generating...',
            template_preview_title: 'Template Preview',
            btn_save: 'Save',
            btn_refine: 'Refine',
            btn_close: 'Close',
            template_name_placeholder: 'Template Name',
            description_placeholder: 'Description',
            variables_title: 'Variables:',
            refine_template_title: 'Refine Template',
            refine_feedback_placeholder: 'What should be changed in the template?',
            btn_apply_changes: 'Apply Changes',
            btn_cancel: 'Cancel',
            no_templates: 'No templates available',
            templates_load_error: 'Could not load templates',

            // Browse tab
            search_placeholder: 'Search notes...',
            no_notes_yet: 'No notes yet',
            no_results: 'No results',
            notes: 'Notes',
            folders: 'Folders',

            // Note modal
            note_title: 'Note',
            btn_edit: 'Edit',
            btn_copy_raw: 'Copy Raw',
            path_label: 'Path:',

            // GitHub modal
            github_connect_title: 'Connect GitHub',
            github_connect_desc: 'Enter the URL of your GitHub repository:',
            btn_connect: 'Connect',

            // Sync
            not_synced: 'Not synced',
            unsynced_changes: 'Unsynced changes',
            synchronized: 'Synchronized',
            no_remote: 'No remote configured',
            offline: 'Offline',

            // Status messages
            status_ready: 'Ready',
            status_processing: 'Processing...',
            status_loading_note: 'Loading note...',
            status_note_saved: 'Note saved!',
            status_copied: 'Copied to clipboard',
            status_please_enter_note: 'Please enter a note',
            status_please_answer: 'Please answer the questions',
            status_processing_answers: 'Processing with answers...',
            status_processing_skip: 'Processing without answers...',
            status_starting_session: 'Starting session...',
            status_session_active: 'Session active',
            status_session_ended: 'Session ended',
            status_extracting: 'Extracting all...',
            status_extraction_complete: 'Extraction complete',
            status_please_enter_desc: 'Please enter a description',
            status_generating_template: 'Generating template...',
            status_template_generated: 'Template generated!',
            status_saving_template: 'Saving template...',
            status_template_saved: 'Template saved!',
            status_refining_template: 'Refining template...',
            status_template_refined: 'Template refined!',
            status_please_enter_feedback: 'Please enter feedback',
            status_template_deleted: 'Template deleted',
            status_template_selected: 'Template selected',
            status_syncing: 'Syncing...',
            status_synced: 'Synced!',
            status_sync_error: 'Sync error:',
            status_connecting_github: 'Connecting to GitHub...',
            status_github_connected: 'GitHub connected!',
            status_please_enter_repo: 'Please enter repository URL',
            status_error: 'Error:',
            status_load_failed: 'Could not load note',

            // Todos tab
            tab_todos: 'Todos',
            todos_title: 'Todo List',
            todo_placeholder: 'Add a new todo...',
            btn_add_todo: 'Add',
            priority_low: 'Low',
            priority_medium: 'Medium',
            priority_high_label: 'High',
            todo_tags_placeholder: 'Tags (comma separated)',
            filter_all: 'All',
            filter_open: 'Open',
            filter_done: 'Done',
            no_todos: 'No todos yet',
            status_todo_added: 'Todo added!',
            status_todo_updated: 'Todo updated',
            status_todo_deleted: 'Todo deleted',
            status_please_enter_todo: 'Please enter a todo',
            todo_open_count: 'open',
            todo_done_count: 'done',
            confirm_delete_todo: 'Delete this todo?',

            // Confirm dialogs
            confirm_delete_template: 'Really delete template?',
        },
        de: {
            // Tabs
            tab_create: 'Neue Notiz',

            // Create tab
            context_placeholder: 'Context (optional, z.B. Meeting-Name)',
            note_placeholder: `Notiz eingeben oder einfügen...

Beispiele:
- Meeting mit Team Alpha, Themen: Roadmap Q2, neue Features
- Idee: Automatisches Backup für Vault
- Heute: Tasks erledigt, morgen Sprint Planning`,
            btn_process: 'Verarbeiten & Speichern',

            // Questions
            questions_title: 'Rückfragen',
            questions_info: 'Beantworte die Fragen für bessere Strukturierung',
            btn_submit_answers: 'Antworten absenden',
            btn_skip: 'Überspringen',
            select_option: '-- Auswählen --',
            other_placeholder: 'Andere...',
            answer_placeholder: 'Antwort eingeben...',

            // Result
            result_title: 'Ergebnis',
            suggestions_title: 'Vorschläge',
            no_tags: 'Keine Tags',
            new_tags: 'Neue Tags:',
            potential_notes: 'Potenzielle neue Notizen:',

            // Refine tab
            refine_title: 'Interaktives Refining',
            refine_desc: 'Lass den AI-Assistenten dir helfen, mehr aus deinen Notizen herauszuholen.',
            mode_probe_desc: 'Tiefergehende Fragen',
            mode_extract_desc: 'Action Items & Entscheidungen',
            mode_improve_desc: 'Verbesserungsvorschläge',
            refine_placeholder: 'Füge hier den Inhalt einer Notiz ein, die du verfeinern möchtest...',
            btn_start_session: 'Session starten',
            chat_placeholder: 'Deine Antwort...',
            btn_send: 'Senden',
            btn_extract_all: 'Alles extrahieren',
            btn_end_session: 'Session beenden',
            extracted_data_title: 'Extrahierte Daten',
            probing_questions: 'Fragen zum Nachdenken:',
            priority_high: '[wichtig]',
            observations: 'Beobachtungen:',
            action_items: 'Action Items:',
            decisions: 'Entscheidungen:',
            improvement_suggestions: 'Verbesserungsvorschläge:',
            no_more_info: 'Keine weiteren Informationen extrahiert.',

            // Templates tab
            templates_title: 'Notiz-Templates',
            templates_desc: 'Verwalte und erstelle Templates für deine Notizen',
            create_template_title: 'Neues Template erstellen',
            template_desc_placeholder: `Beschreibe das Template, z.B.:
- 1:1 Meeting mit Mitarbeiter
- Sprint Retrospective
- Buch-Notizen mit Zitaten
- Projekt-Kickoff Meeting`,
            type_general: 'Allgemein',
            type_idea: 'Idee',
            type_project: 'Projekt',
            model_select_title: 'AI-Modell für Template-Generierung',
            loading_models: 'Lade Modelle...',
            btn_generate: 'Template generieren',
            generating: 'Generiere...',
            template_preview_title: 'Template Vorschau',
            btn_save: 'Speichern',
            btn_refine: 'Verfeinern',
            btn_close: 'Schließen',
            template_name_placeholder: 'Template Name',
            description_placeholder: 'Beschreibung',
            variables_title: 'Variablen:',
            refine_template_title: 'Template verfeinern',
            refine_feedback_placeholder: 'Was soll am Template geändert werden?',
            btn_apply_changes: 'Änderungen anwenden',
            btn_cancel: 'Abbrechen',
            no_templates: 'Keine Templates vorhanden',
            templates_load_error: 'Templates konnten nicht geladen werden',

            // Browse tab
            search_placeholder: 'Notizen durchsuchen...',
            no_notes_yet: 'Noch keine Notizen vorhanden',
            no_results: 'Keine Ergebnisse',
            notes: 'Notizen',
            folders: 'Ordner',

            // Note modal
            note_title: 'Notiz',
            btn_edit: 'Bearbeiten',
            btn_copy_raw: 'Raw kopieren',
            path_label: 'Pfad:',

            // GitHub modal
            github_connect_title: 'GitHub verbinden',
            github_connect_desc: 'Gib die URL deines GitHub Repositories ein:',
            btn_connect: 'Verbinden',

            // Sync
            not_synced: 'Nicht synchronisiert',
            unsynced_changes: 'Ungesyncte Änderungen',
            synchronized: 'Synchronisiert',
            no_remote: 'Kein Remote konfiguriert',
            offline: 'Offline',

            // Status messages
            status_ready: 'Bereit',
            status_processing: 'Verarbeite...',
            status_loading_note: 'Lade Notiz...',
            status_note_saved: 'Notiz gespeichert!',
            status_copied: 'In Zwischenablage kopiert',
            status_please_enter_note: 'Bitte Notiz eingeben',
            status_please_answer: 'Bitte Fragen beantworten',
            status_processing_answers: 'Verarbeite mit Antworten...',
            status_processing_skip: 'Verarbeite ohne Antworten...',
            status_starting_session: 'Starte Session...',
            status_session_active: 'Session aktiv',
            status_session_ended: 'Session beendet',
            status_extracting: 'Extrahiere alles...',
            status_extraction_complete: 'Extraktion abgeschlossen',
            status_please_enter_desc: 'Bitte Beschreibung eingeben',
            status_generating_template: 'Generiere Template...',
            status_template_generated: 'Template generiert!',
            status_saving_template: 'Speichere Template...',
            status_template_saved: 'Template gespeichert!',
            status_refining_template: 'Verfeinere Template...',
            status_template_refined: 'Template verfeinert!',
            status_please_enter_feedback: 'Bitte Feedback eingeben',
            status_template_deleted: 'Template gelöscht',
            status_template_selected: 'Template ausgewählt',
            status_syncing: 'Synchronisiere...',
            status_synced: 'Synchronisiert!',
            status_sync_error: 'Sync-Fehler:',
            status_connecting_github: 'Verbinde mit GitHub...',
            status_github_connected: 'GitHub verbunden!',
            status_please_enter_repo: 'Bitte Repository-URL eingeben',
            status_error: 'Fehler:',
            status_load_failed: 'Notiz konnte nicht geladen werden',

            // Todos tab
            tab_todos: 'Todos',
            todos_title: 'Aufgabenliste',
            todo_placeholder: 'Neue Aufgabe hinzufügen...',
            btn_add_todo: 'Hinzufügen',
            priority_low: 'Niedrig',
            priority_medium: 'Mittel',
            priority_high_label: 'Hoch',
            todo_tags_placeholder: 'Tags (kommagetrennt)',
            filter_all: 'Alle',
            filter_open: 'Offen',
            filter_done: 'Erledigt',
            no_todos: 'Noch keine Aufgaben',
            status_todo_added: 'Aufgabe hinzugefügt!',
            status_todo_updated: 'Aufgabe aktualisiert',
            status_todo_deleted: 'Aufgabe gelöscht',
            status_please_enter_todo: 'Bitte Aufgabe eingeben',
            todo_open_count: 'offen',
            todo_done_count: 'erledigt',
            confirm_delete_todo: 'Aufgabe wirklich löschen?',

            // Confirm dialogs
            confirm_delete_template: 'Template wirklich löschen?',
        }
    },

    t(key) {
        return this.translations[this.currentLang]?.[key] || this.translations['en'][key] || key;
    },

    setLang(lang) {
        this.currentLang = lang;
        localStorage.setItem('lang', lang);
        document.documentElement.lang = lang;
        this.updateUI();
    },

    toggleLang() {
        const newLang = this.currentLang === 'en' ? 'de' : 'en';
        this.setLang(newLang);
        return newLang;
    },

    updateUI() {
        // Update elements with data-i18n attribute
        document.querySelectorAll('[data-i18n]').forEach(el => {
            const key = el.dataset.i18n;
            el.textContent = this.t(key);
        });

        // Update placeholders
        document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
            const key = el.dataset.i18nPlaceholder;
            el.placeholder = this.t(key);
        });

        // Update titles
        document.querySelectorAll('[data-i18n-title]').forEach(el => {
            const key = el.dataset.i18nTitle;
            el.title = this.t(key);
        });

        // Update lang toggle button
        const langBtn = document.getElementById('langToggle');
        if (langBtn) {
            langBtn.textContent = this.currentLang.toUpperCase();
        }
    }
};

// =============================================================================
// MARKDOWN RENDERER
// =============================================================================
const MarkdownRenderer = {
    initialized: false,

    init() {
        if (this.initialized || typeof marked === 'undefined') return;

        marked.setOptions({
            gfm: true,
            breaks: true,
            highlight: function(code, lang) {
                if (typeof hljs !== 'undefined' && lang && hljs.getLanguage(lang)) {
                    try {
                        return hljs.highlight(code, { language: lang }).value;
                    } catch (e) {}
                }
                return code;
            }
        });

        this.initialized = true;
    },

    extractFrontmatter(markdown) {
        const frontmatterRegex = /^---\n([\s\S]*?)\n---\n?/;
        const match = markdown.match(frontmatterRegex);

        if (!match) return { frontmatter: null, content: markdown };

        const frontmatterStr = match[1];
        const content = markdown.slice(match[0].length);
        const frontmatter = {};

        frontmatterStr.split('\n').forEach(line => {
            const colonIndex = line.indexOf(':');
            if (colonIndex > 0) {
                const key = line.slice(0, colonIndex).trim();
                let value = line.slice(colonIndex + 1).trim();

                // Handle arrays like tags: [tag1, tag2]
                if (value.startsWith('[') && value.endsWith(']')) {
                    value = value.slice(1, -1).split(',').map(v => v.trim());
                }
                frontmatter[key] = value;
            }
        });

        return { frontmatter, content };
    },

    processWikilinks(html) {
        // [[link]] -> wikilink span
        return html.replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, (match, link, alias) => {
            const displayText = alias || link;
            return `<span class="wikilink" data-link="${link}">${displayText}</span>`;
        });
    },

    renderFrontmatter(frontmatter) {
        if (!frontmatter || Object.keys(frontmatter).length === 0) return '';

        let html = '<div class="frontmatter-display">';

        for (const [key, value] of Object.entries(frontmatter)) {
            if (key === 'tags' && Array.isArray(value)) {
                html += `<div class="fm-row">
                    <span class="fm-key">${key}:</span>
                    <span class="fm-tags">${value.map(t => `<span class="fm-tag">#${t}</span>`).join('')}</span>
                </div>`;
            } else if (Array.isArray(value)) {
                html += `<div class="fm-row">
                    <span class="fm-key">${key}:</span>
                    <span class="fm-value">${value.join(', ')}</span>
                </div>`;
            } else {
                html += `<div class="fm-row">
                    <span class="fm-key">${key}:</span>
                    <span class="fm-value">${value}</span>
                </div>`;
            }
        }

        html += '</div>';
        return html;
    },

    render(markdown) {
        this.init();

        if (!markdown) return '';

        const { frontmatter, content } = this.extractFrontmatter(markdown);

        let html = '';
        if (frontmatter) {
            html += this.renderFrontmatter(frontmatter);
        }

        if (typeof marked !== 'undefined') {
            html += marked.parse(content);
        } else {
            // Fallback: basic rendering
            html += `<pre>${content}</pre>`;
        }

        html = this.processWikilinks(html);

        return html;
    }
};

// =============================================================================
// NOTE VIEWER (Modal)
// =============================================================================
const NoteViewer = {
    modal: null,
    currentPath: null,
    currentContent: null,

    init() {
        this.modal = document.getElementById('noteModal');
        if (!this.modal) return;

        // Event listeners
        document.getElementById('noteModalBackdrop')?.addEventListener('click', () => this.close());
        document.getElementById('noteModalClose')?.addEventListener('click', () => this.close());
        document.getElementById('noteModalRefine')?.addEventListener('click', () => this.handleRefine());
        document.getElementById('noteModalEdit')?.addEventListener('click', () => this.handleEdit());
        document.getElementById('noteModalCopyRaw')?.addEventListener('click', () => this.handleCopyRaw());

        // ESC to close
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && !this.modal.hidden) {
                this.close();
            }
        });
    },

    async open(path) {
        if (!this.modal) this.init();

        try {
            setStatus(i18n.t('status_loading_note'), 'loading');

            const response = await fetch(`${API_BASE}/notes/${path}`);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || i18n.t('status_load_failed'));
            }

            this.currentPath = path;
            this.currentContent = data.content;

            // Set title
            const title = path.split('/').pop().replace('.md', '');
            document.getElementById('noteModalTitle').textContent = title;

            // Set meta info
            const metaEl = document.getElementById('noteModalMeta');
            metaEl.innerHTML = `<span>${i18n.t('path_label')} ${path}</span>`;

            // Render markdown
            const bodyEl = document.getElementById('noteModalBody');
            bodyEl.innerHTML = MarkdownRenderer.render(data.content);

            // Show modal
            this.modal.hidden = false;
            document.body.style.overflow = 'hidden';

            setStatus(i18n.t('status_ready'), 'ready');
        } catch (error) {
            console.error('Failed to load note:', error);
            setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
        }
    },

    close() {
        if (this.modal) {
            this.modal.hidden = true;
            document.body.style.overflow = '';
        }
    },

    handleRefine() {
        if (this.currentContent) {
            el.refineNoteContent.value = this.currentContent;
            this.close();
            switchTab('refine');
        }
    },

    handleEdit() {
        if (this.currentContent) {
            el.noteContent.value = this.currentContent;
            this.close();
            switchTab('create');
        }
    },

    async handleCopyRaw() {
        if (this.currentContent) {
            try {
                await navigator.clipboard.writeText(this.currentContent);
                setStatus(i18n.t('status_copied'), 'success');
            } catch (e) {
                // Fallback
                const textarea = document.createElement('textarea');
                textarea.value = this.currentContent;
                document.body.appendChild(textarea);
                textarea.select();
                document.execCommand('copy');
                document.body.removeChild(textarea);
                setStatus(i18n.t('status_copied'), 'success');
            }
        }
    }
};

// =============================================================================
// STATE
// =============================================================================
const state = {
    // Create tab
    selectedType: '',
    pendingQuestions: [],
    currentResult: null,
    originalContent: '',

    // Refine tab
    refineSessionId: null,
    refineMode: 'probe',
    refineNoteContent: '',
    chatHistory: [],

    // Browse tab
    searchQuery: '',

    // Todos tab
    todos: [],
    todoFilter: 'all',

    // Templates tab
    templates: [],
    currentTemplate: null,
    previewTemplate: null,
};

// =============================================================================
// DOM ELEMENTS
// =============================================================================
const el = {
    // Status
    statusDot: document.querySelector('.status-dot'),
    statusText: document.querySelector('.status-text'),

    // Tabs
    tabBtns: document.querySelectorAll('.tab-btn'),
    tabContents: document.querySelectorAll('.tab-content'),

    // Create tab
    noteContent: document.getElementById('noteContent'),
    context: document.getElementById('context'),
    submitBtn: document.getElementById('submitBtn'),
    clearBtn: document.getElementById('clearBtn'),
    questionsSection: document.getElementById('questionsSection'),
    questionsList: document.getElementById('questionsList'),
    submitAnswers: document.getElementById('submitAnswers'),
    skipQuestions: document.getElementById('skipQuestions'),
    resultSection: document.getElementById('resultSection'),
    resultTitle: document.getElementById('resultTitle'),
    resultType: document.getElementById('resultType'),
    resultTags: document.getElementById('resultTags'),
    resultPath: document.getElementById('resultPath'),
    resultStatus: document.getElementById('resultStatus'),
    resultContent: document.getElementById('resultContent'),
    resultContentRendered: document.getElementById('resultContentRendered'),
    contentToggleBtns: document.querySelectorAll('.content-toggle .toggle-btn'),
    executionInfo: document.getElementById('executionInfo'),
    suggestions: document.getElementById('suggestions'),
    suggestionsList: document.getElementById('suggestionsList'),
    refineResultBtn: document.getElementById('refineResultBtn'),

    // Refine tab
    modeBtns: document.querySelectorAll('.mode-btn'),
    refineInputSection: document.getElementById('refineInputSection'),
    refineNoteContent: document.getElementById('refineNoteContent'),
    startRefineBtn: document.getElementById('startRefineBtn'),
    refineChatSection: document.getElementById('refineChatSection'),
    chatMessages: document.getElementById('chatMessages'),
    chatInput: document.getElementById('chatInput'),
    sendChatBtn: document.getElementById('sendChatBtn'),
    extractAllBtn: document.getElementById('extractAllBtn'),
    endSessionBtn: document.getElementById('endSessionBtn'),
    extractedData: document.getElementById('extractedData'),
    extractedActionItems: document.getElementById('extractedActionItems'),
    extractedDecisions: document.getElementById('extractedDecisions'),
    extractedInsights: document.getElementById('extractedInsights'),

    // Browse tab
    searchInput: document.getElementById('searchInput'),
    vaultStats: document.getElementById('vaultStats'),
    recentNotes: document.getElementById('recentNotes'),

    // Templates tab
    templatesGrid: document.getElementById('templatesGrid'),
    templateDescription: document.getElementById('templateDescription'),
    templateType: document.getElementById('templateType'),
    generateTemplateBtn: document.getElementById('generateTemplateBtn'),
    templatePreview: document.getElementById('templatePreview'),
    previewName: document.getElementById('previewName'),
    previewDescription: document.getElementById('previewDescription'),
    previewVariables: document.getElementById('previewVariables'),
    previewContent: document.getElementById('previewContent'),
    saveTemplateBtn: document.getElementById('saveTemplateBtn'),
    refineTemplateBtn: document.getElementById('refineTemplateBtn'),
    closePreviewBtn: document.getElementById('closePreviewBtn'),
    templateRefine: document.getElementById('templateRefine'),
    refineFeedback: document.getElementById('refineFeedback'),
    submitRefineBtn: document.getElementById('submitRefineBtn'),
    cancelRefineBtn: document.getElementById('cancelRefineBtn'),

    // Todos tab
    todoInput: document.getElementById('todoInput'),
    todoPriority: document.getElementById('todoPriority'),
    todoDueDate: document.getElementById('todoDueDate'),
    todoTags: document.getElementById('todoTags'),
    addTodoBtn: document.getElementById('addTodoBtn'),
    todoList: document.getElementById('todoList'),
    todosOpenCount: document.getElementById('todosOpenCount'),
    todosDoneCount: document.getElementById('todosDoneCount'),
    todoFilterBtns: document.querySelectorAll('.todo-filter-btn'),

    // Footer
    syncBtn: document.getElementById('syncBtn'),
    syncText: document.getElementById('syncText'),

    // GitHub Modal
    githubModal: document.getElementById('githubModal'),
    githubModalBackdrop: document.getElementById('githubModalBackdrop'),
    githubModalClose: document.getElementById('githubModalClose'),
    githubRepoUrl: document.getElementById('githubRepoUrl'),
    githubConnectBtn: document.getElementById('githubConnectBtn'),
    githubCancelBtn: document.getElementById('githubCancelBtn'),
};

// =============================================================================
// INITIALIZATION
// =============================================================================
document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    initTypeSelector();
    initCreateTab();
    initRefineTab();
    initTodosTab();
    initTemplatesTab();
    initBrowseTab();
    initSync();
    initContentToggle();
    initLanguageToggle();
    NoteViewer.init();
    MarkdownRenderer.init();
    loadRecentNotes();
    loadVaultStats();
    checkSyncStatus();
    loadAvailableModels();

    // Apply initial language
    i18n.updateUI();
});

// =============================================================================
// LANGUAGE TOGGLE
// =============================================================================
function initLanguageToggle() {
    const langBtn = document.getElementById('langToggle');
    if (langBtn) {
        langBtn.textContent = i18n.currentLang.toUpperCase();
        langBtn.addEventListener('click', () => {
            const newLang = i18n.toggleLang();
            langBtn.textContent = newLang.toUpperCase();

            // Reload templates if on templates tab
            if (document.querySelector('[data-tab="templates"].active')) {
                loadTemplates();
            }
        });
    }
    // Set initial HTML lang attribute
    document.documentElement.lang = i18n.currentLang;
}

// =============================================================================
// CONTENT TOGGLE (Rendered/Raw)
// =============================================================================
function initContentToggle() {
    el.contentToggleBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const view = btn.dataset.view;
            el.contentToggleBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            if (view === 'rendered') {
                el.resultContentRendered.hidden = false;
                el.resultContent.hidden = true;
            } else {
                el.resultContentRendered.hidden = true;
                el.resultContent.hidden = false;
            }
        });
    });
}

// =============================================================================
// TABS
// =============================================================================
function initTabs() {
    el.tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.dataset.tab;
            switchTab(tabId);
        });
    });
}

function switchTab(tabId) {
    el.tabBtns.forEach(b => b.classList.remove('active'));
    el.tabContents.forEach(c => c.classList.remove('active'));

    document.querySelector(`[data-tab="${tabId}"]`).classList.add('active');
    document.getElementById(`tab-${tabId}`).classList.add('active');

    // Load data for browse tab
    if (tabId === 'browse') {
        loadRecentNotes();
        loadVaultStats();
    }

    // Load todos when switching to todos tab
    if (tabId === 'todos') {
        loadTodos();
    }

    // Load templates when switching to templates tab
    if (tabId === 'templates') {
        loadTemplates();
    }
}

// =============================================================================
// STATUS
// =============================================================================
function setStatus(text, type = 'ready') {
    el.statusText.textContent = text;
    el.statusDot.className = 'status-dot';
    if (type === 'loading') el.statusDot.classList.add('loading');
    if (type === 'error') el.statusDot.classList.add('error');
    if (type === 'success') el.statusDot.classList.add('success');
}

// =============================================================================
// CREATE TAB
// =============================================================================
function initTypeSelector() {
    document.querySelectorAll('.type-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.type-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            state.selectedType = btn.dataset.type;
        });
    });
}

function initCreateTab() {
    el.submitBtn.addEventListener('click', handleSubmit);
    el.clearBtn.addEventListener('click', handleClear);
    el.submitAnswers.addEventListener('click', handleSubmitAnswers);
    el.skipQuestions.addEventListener('click', handleSkipQuestions);
    el.refineResultBtn?.addEventListener('click', handleRefineFromResult);

    // Keyboard shortcut: Ctrl/Cmd + Enter to submit
    el.noteContent.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            handleSubmit();
        }
    });
}

async function handleSubmit() {
    const content = el.noteContent.value.trim();
    if (!content) {
        setStatus(i18n.t('status_please_enter_note'), 'error');
        return;
    }

    state.originalContent = content;
    setStatus(i18n.t('status_processing'), 'loading');
    el.submitBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/notes/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content,
                note_type: state.selectedType || null,
                context: el.context.value.trim() || null,
                language: i18n.currentLang,
            }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || i18n.t('status_error'));
        }

        if (data.needs_clarification && data.clarification_questions?.length > 0) {
            state.pendingQuestions = data.clarification_questions;
            showQuestions(data.clarification_questions);
            setStatus(i18n.t('status_please_answer'), 'ready');
        } else if (data.success) {
            state.currentResult = data;
            showResult(data);
            setStatus(i18n.t('status_note_saved'), 'success');
            loadRecentNotes();
        }
    } catch (error) {
        console.error('Submit error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    } finally {
        el.submitBtn.disabled = false;
    }
}

function handleClear() {
    el.noteContent.value = '';
    el.context.value = '';
    el.questionsSection.hidden = true;
    el.resultSection.hidden = true;
    state.pendingQuestions = [];
    state.currentResult = null;
    state.originalContent = '';
    setStatus(i18n.t('status_ready'), 'ready');
}

function showQuestions(questions) {
    el.questionsSection.hidden = false;
    el.resultSection.hidden = true;

    el.questionsList.innerHTML = questions.map((q, i) => {
        const inputType = q.input_type || 'text';
        const suggestions = q.suggestions || [];
        const required = q.required ? '<span class="required">*</span>' : '';

        let inputHtml = '';

        if (inputType === 'single_select' && suggestions.length > 0) {
            inputHtml = `
                <select id="q_${i}" data-field="${q.field}">
                    <option value="">${i18n.t('select_option')}</option>
                    ${suggestions.map(s => `<option value="${s}">${s}</option>`).join('')}
                </select>`;
        } else if (inputType === 'multi_select' && suggestions.length > 0) {
            inputHtml = `
                <div class="multi-select" id="q_${i}" data-field="${q.field}">
                    ${suggestions.map(s => `
                        <label class="checkbox-label">
                            <input type="checkbox" value="${s}"> ${s}
                        </label>
                    `).join('')}
                    <input type="text" class="other-input" placeholder="${i18n.t('other_placeholder')}">
                </div>`;
        } else if (inputType === 'date') {
            inputHtml = `<input type="date" id="q_${i}" data-field="${q.field}">`;
        } else {
            inputHtml = `<input type="text" id="q_${i}" data-field="${q.field}" placeholder="${i18n.t('answer_placeholder')}">`;
        }

        return `
            <div class="question-item">
                <label>${q.question} ${required}</label>
                ${inputHtml}
            </div>
        `;
    }).join('');
}

async function handleSubmitAnswers() {
    const answers = {};

    state.pendingQuestions.forEach((q, i) => {
        const element = document.getElementById(`q_${i}`);
        if (!element) return;

        const field = q.field;

        if (element.classList.contains('multi-select')) {
            const checked = element.querySelectorAll('input[type="checkbox"]:checked');
            const values = Array.from(checked).map(c => c.value);
            const other = element.querySelector('.other-input')?.value.trim();
            if (other) values.push(other);
            answers[field] = values.join(', ');
        } else {
            answers[field] = element.value;
        }
    });

    setStatus(i18n.t('status_processing_answers'), 'loading');
    el.submitAnswers.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/notes/clarify`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: state.originalContent,
                note_type: state.selectedType || null,
                context: el.context.value.trim() || null,
                answers,
                language: i18n.currentLang,
            }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || i18n.t('status_error'));
        }

        state.currentResult = data;
        el.questionsSection.hidden = true;
        showResult(data);
        setStatus(i18n.t('status_note_saved'), 'success');
        loadRecentNotes();
    } catch (error) {
        console.error('Clarify error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    } finally {
        el.submitAnswers.disabled = false;
    }
}

async function handleSkipQuestions() {
    // Re-submit without clarification
    setStatus(i18n.t('status_processing_skip'), 'loading');

    try {
        const response = await fetch(`${API_BASE}/notes/clarify`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                content: state.originalContent,
                note_type: state.selectedType || null,
                context: el.context.value.trim() || null,
                answers: {},
                language: i18n.currentLang,
            }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || i18n.t('status_error'));
        }

        state.currentResult = data;
        el.questionsSection.hidden = true;
        showResult(data);
        setStatus(i18n.t('status_note_saved'), 'success');
        loadRecentNotes();
    } catch (error) {
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    }
}

function showResult(data) {
    el.questionsSection.hidden = true;
    el.resultSection.hidden = false;

    el.resultTitle.textContent = data.title || 'Untitled';
    el.resultType.textContent = data.note_type || 'general';
    el.resultPath.textContent = data.file_path || '';

    // Tags - handle both string and object format
    if (data.tags && data.tags.length > 0) {
        el.resultTags.innerHTML = data.tags.map(t => {
            const tagName = typeof t === 'string' ? t : t.tag;
            const confidence = typeof t === 'object' ? t.confidence : null;
            const confClass = confidence && confidence < 0.7 ? 'low-conf' : '';
            return `<span class="tag ${confClass}">#${tagName}</span>`;
        }).join('');
    } else {
        el.resultTags.innerHTML = `<span class="no-tags">${i18n.t('no_tags')}</span>`;
    }

    // Git status
    const commitIcon = data.git_committed ? '!' : 'x';
    const pushIcon = data.git_pushed ? '!' : 'o';
    el.resultStatus.innerHTML = `
        <span class="${data.git_committed ? 'committed' : 'not-committed'}">${commitIcon} Committed</span>
        <span class="${data.git_pushed ? 'committed' : 'not-committed'}">${pushIcon} Pushed</span>
    `;

    // Execution info
    if (data.skills_executed) {
        const fallbackInfo = data.fallbacks_used?.length > 0
            ? ` (Fallbacks: ${data.fallbacks_used.join(', ')})`
            : '';
        el.executionInfo.innerHTML = `
            <small>Skills: ${data.skills_executed.join(' > ')} | ${data.processing_time_ms}ms${fallbackInfo}</small>
        `;
    }

    // Suggestions
    const hasSuggestions = (data.new_tags_to_learn?.length > 0) || (data.potential_new_notes?.length > 0);
    el.suggestions.hidden = !hasSuggestions;

    if (hasSuggestions) {
        let suggestionsHtml = '';

        if (data.new_tags_to_learn?.length > 0) {
            suggestionsHtml += `<div class="suggestion-group"><strong>${i18n.t('new_tags')}</strong><ul>`;
            data.new_tags_to_learn.forEach(t => {
                suggestionsHtml += `<li>#${t.tag}: ${t.description || ''}</li>`;
            });
            suggestionsHtml += '</ul></div>';
        }

        if (data.potential_new_notes?.length > 0) {
            suggestionsHtml += `<div class="suggestion-group"><strong>${i18n.t('potential_notes')}</strong><ul>`;
            data.potential_new_notes.forEach(n => {
                suggestionsHtml += `<li>${n.title} - ${n.reason}</li>`;
            });
            suggestionsHtml += '</ul></div>';
        }

        el.suggestionsList.innerHTML = suggestionsHtml;
    }

    // Content - Raw
    el.resultContent.textContent = data.content || '';

    // Content - Rendered
    el.resultContentRendered.innerHTML = MarkdownRenderer.render(data.content || '');

    // Reset toggle to rendered view
    el.contentToggleBtns.forEach(btn => {
        btn.classList.toggle('active', btn.dataset.view === 'rendered');
    });
    el.resultContentRendered.hidden = false;
    el.resultContent.hidden = true;
}

function handleRefineFromResult() {
    if (state.currentResult?.content) {
        el.refineNoteContent.value = state.currentResult.content;
        switchTab('refine');
    }
}

// =============================================================================
// REFINE TAB
// =============================================================================
function initRefineTab() {
    // Mode selector
    el.modeBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            el.modeBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            state.refineMode = btn.dataset.mode;
        });
    });

    el.startRefineBtn.addEventListener('click', handleStartRefine);
    el.sendChatBtn.addEventListener('click', handleSendChat);
    el.extractAllBtn.addEventListener('click', handleExtractAll);
    el.endSessionBtn.addEventListener('click', handleEndSession);

    // Enter to send in chat
    el.chatInput.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            handleSendChat();
        }
    });
}

async function handleStartRefine() {
    const content = el.refineNoteContent.value.trim();
    if (!content) {
        setStatus(i18n.t('status_please_enter_note'), 'error');
        return;
    }

    state.refineNoteContent = content;
    setStatus(i18n.t('status_starting_session'), 'loading');
    el.startRefineBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/refine/start`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                note_content: content,
                note_type: 'general',
                mode: state.refineMode,
                language: i18n.currentLang,
            }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || i18n.t('status_error'));
        }

        state.refineSessionId = data.session_id;
        state.chatHistory = [];

        // Switch to chat view
        el.refineInputSection.hidden = true;
        el.refineChatSection.hidden = false;
        el.extractedData.hidden = true;

        // Clear and add initial response
        el.chatMessages.innerHTML = '';
        addChatMessage('assistant', formatRefineResponse(data));

        setStatus(i18n.t('status_session_active'), 'success');
    } catch (error) {
        console.error('Start refine error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    } finally {
        el.startRefineBtn.disabled = false;
    }
}

async function handleSendChat() {
    const message = el.chatInput.value.trim();
    if (!message || !state.refineSessionId) return;

    // Add user message to chat
    addChatMessage('user', message);
    el.chatInput.value = '';

    setStatus(i18n.t('status_processing'), 'loading');
    el.sendChatBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/refine/continue`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: state.refineSessionId,
                user_response: message,
                mode: state.refineMode,
                language: i18n.currentLang,
            }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || i18n.t('status_error'));
        }

        addChatMessage('assistant', formatRefineResponse(data));
        setStatus(i18n.t('status_ready'), 'ready');
    } catch (error) {
        console.error('Chat error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    } finally {
        el.sendChatBtn.disabled = false;
    }
}

function addChatMessage(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `chat-message ${role}`;
    messageDiv.innerHTML = content;
    el.chatMessages.appendChild(messageDiv);
    el.chatMessages.scrollTop = el.chatMessages.scrollHeight;

    state.chatHistory.push({ role, content });
}

function formatRefineResponse(data) {
    let html = '';

    // Probing questions
    if (data.probing_questions?.length > 0) {
        html += `<div class="probing-questions"><strong>${i18n.t('probing_questions')}</strong><ul>`;
        data.probing_questions.forEach(q => {
            const priority = q.priority === 'high' ? ` <span class="priority-high">${i18n.t('priority_high')}</span>` : '';
            html += `<li>${q.question}${priority}<br><small>${q.purpose}</small></li>`;
        });
        html += '</ul></div>';
    }

    // Insights
    if (data.insights?.length > 0) {
        html += `<div class="insights"><strong>${i18n.t('observations')}</strong><ul>`;
        data.insights.forEach(i => {
            html += `<li>${i}</li>`;
        });
        html += '</ul></div>';
    }

    // Action items
    if (data.action_items?.length > 0) {
        html += `<div class="action-items"><strong>${i18n.t('action_items')}</strong><ul>`;
        data.action_items.forEach(item => {
            const owner = item.owner ? ` [@${item.owner}]` : '';
            const due = item.due ? ` (${item.due})` : '';
            html += `<li>${item.task}${owner}${due}</li>`;
        });
        html += '</ul></div>';
    }

    // Decisions
    if (data.decisions?.length > 0) {
        html += `<div class="decisions"><strong>${i18n.t('decisions')}</strong><ul>`;
        data.decisions.forEach(d => {
            html += `<li>${d}</li>`;
        });
        html += '</ul></div>';
    }

    // Suggestions
    if (data.suggestions?.length > 0) {
        html += `<div class="suggestions"><strong>${i18n.t('improvement_suggestions')}</strong><ul>`;
        data.suggestions.forEach(s => {
            html += `<li><span class="suggestion-type">[${s.type}]</span> ${s.suggestion}</li>`;
        });
        html += '</ul></div>';
    }

    // Message if empty
    if (!html) {
        html = `<p>${i18n.t('no_more_info')}</p>`;
    }

    return html;
}

async function handleExtractAll() {
    if (!state.refineSessionId) return;

    setStatus(i18n.t('status_extracting'), 'loading');
    el.extractAllBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/refine/extract/${state.refineSessionId}`, {
            method: 'POST',
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || i18n.t('status_error'));
        }

        // Show extracted data
        el.extractedData.hidden = false;

        if (data.action_items?.length > 0) {
            el.extractedActionItems.innerHTML = `<h4>${i18n.t('action_items')}</h4><ul>` +
                data.action_items.map(i => `<li>${i.task}</li>`).join('') + '</ul>';
        }

        if (data.decisions?.length > 0) {
            el.extractedDecisions.innerHTML = `<h4>${i18n.t('decisions')}</h4><ul>` +
                data.decisions.map(d => `<li>${d}</li>`).join('') + '</ul>';
        }

        if (data.key_insights?.length > 0) {
            el.extractedInsights.innerHTML = '<h4>Key Insights</h4><ul>' +
                data.key_insights.map(i => `<li>${i}</li>`).join('') + '</ul>';
        }

        setStatus(i18n.t('status_extraction_complete'), 'success');
    } catch (error) {
        console.error('Extract error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    } finally {
        el.extractAllBtn.disabled = false;
    }
}

async function handleEndSession() {
    if (state.refineSessionId) {
        try {
            await fetch(`${API_BASE}/refine/${state.refineSessionId}`, { method: 'DELETE' });
        } catch (e) {
            console.error('Failed to end session:', e);
        }
    }

    state.refineSessionId = null;
    state.chatHistory = [];

    el.refineInputSection.hidden = false;
    el.refineChatSection.hidden = true;
    el.extractedData.hidden = true;
    el.chatMessages.innerHTML = '';

    setStatus(i18n.t('status_session_ended'), 'ready');
}

// =============================================================================
// TODOS TAB
// =============================================================================
function initTodosTab() {
    el.addTodoBtn?.addEventListener('click', handleAddTodo);

    // Enter to add in input
    el.todoInput?.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            handleAddTodo();
        }
    });

    // Filter buttons
    el.todoFilterBtns?.forEach(btn => {
        btn.addEventListener('click', () => {
            el.todoFilterBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            state.todoFilter = btn.dataset.filter;
            renderTodos();
        });
    });
}

async function loadTodos() {
    try {
        const response = await fetch(`${API_BASE}/todos/`);
        const data = await response.json();

        state.todos = data.todos || [];
        updateTodoStats(data.open_count || 0, data.done_count || 0);
        renderTodos();
    } catch (error) {
        console.error('Failed to load todos:', error);
    }
}

function updateTodoStats(open, done) {
    if (el.todosOpenCount) {
        el.todosOpenCount.textContent = `${open} ${i18n.t('todo_open_count')}`;
    }
    if (el.todosDoneCount) {
        el.todosDoneCount.textContent = `${done} ${i18n.t('todo_done_count')}`;
    }
}

function renderTodos() {
    if (!el.todoList) return;

    let filtered = state.todos;
    if (state.todoFilter === 'open') {
        filtered = state.todos.filter(t => !t.done);
    } else if (state.todoFilter === 'done') {
        filtered = state.todos.filter(t => t.done);
    }

    if (filtered.length === 0) {
        el.todoList.innerHTML = `<p class="empty-state">${i18n.t('no_todos')}</p>`;
        return;
    }

    el.todoList.innerHTML = filtered.map(todo => {
        const doneClass = todo.done ? 'done' : '';
        const priorityClass = `priority-${todo.priority}`;
        const checkedAttr = todo.done ? 'checked' : '';

        let metaHtml = '';

        // Priority badge
        metaHtml += `<span class="todo-priority-badge ${todo.priority}">${todo.priority}</span>`;

        // Due date
        if (todo.due) {
            const isOverdue = !todo.done && new Date(todo.due) < new Date();
            const overdueClass = isOverdue ? 'overdue' : '';
            metaHtml += `<span class="todo-due ${overdueClass}">${todo.due}</span>`;
        }

        // Tags
        if (todo.tags && todo.tags.length > 0) {
            metaHtml += todo.tags.map(t => `<span class="todo-tag">#${t}</span>`).join('');
        }

        // Done date
        if (todo.done_date) {
            metaHtml += `<span class="todo-done-date">${todo.done_date}</span>`;
        }

        return `
            <div class="todo-item ${doneClass} ${priorityClass}" data-id="${todo.id}">
                <input type="checkbox" class="todo-checkbox" ${checkedAttr} data-id="${todo.id}">
                <div class="todo-body">
                    <span class="todo-text">${escapeHtml(todo.text)}</span>
                    <div class="todo-meta">${metaHtml}</div>
                </div>
                <div class="todo-actions">
                    <button class="todo-delete-btn" data-id="${todo.id}" title="Delete">x</button>
                </div>
            </div>
        `;
    }).join('');

    // Attach event listeners
    el.todoList.querySelectorAll('.todo-checkbox').forEach(cb => {
        cb.addEventListener('change', () => handleToggleTodo(cb.dataset.id, cb.checked));
    });

    el.todoList.querySelectorAll('.todo-delete-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            handleDeleteTodo(btn.dataset.id);
        });
    });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

async function handleAddTodo() {
    const text = el.todoInput?.value.trim();
    if (!text) {
        setStatus(i18n.t('status_please_enter_todo'), 'error');
        return;
    }

    const priority = el.todoPriority?.value || 'medium';
    const due = el.todoDueDate?.value || null;
    const tagsRaw = el.todoTags?.value.trim() || '';
    const tags = tagsRaw ? tagsRaw.split(',').map(t => t.trim()).filter(Boolean) : [];

    el.addTodoBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/todos/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text, priority, due, tags }),
        });

        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || i18n.t('status_error'));
        }

        // Clear form
        el.todoInput.value = '';
        el.todoDueDate.value = '';
        el.todoTags.value = '';
        el.todoPriority.value = 'medium';

        await loadTodos();
        setStatus(i18n.t('status_todo_added'), 'success');
    } catch (error) {
        console.error('Add todo error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    } finally {
        el.addTodoBtn.disabled = false;
    }
}

async function handleToggleTodo(todoId, done) {
    try {
        const response = await fetch(`${API_BASE}/todos/${todoId}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ done }),
        });

        if (!response.ok) {
            throw new Error('Failed to update todo');
        }

        await loadTodos();
        setStatus(i18n.t('status_todo_updated'), 'success');
    } catch (error) {
        console.error('Toggle todo error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    }
}

async function handleDeleteTodo(todoId) {
    if (!confirm(i18n.t('confirm_delete_todo'))) return;

    try {
        const response = await fetch(`${API_BASE}/todos/${todoId}`, {
            method: 'DELETE',
        });

        if (!response.ok) {
            throw new Error('Failed to delete todo');
        }

        await loadTodos();
        setStatus(i18n.t('status_todo_deleted'), 'success');
    } catch (error) {
        console.error('Delete todo error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    }
}

// =============================================================================
// TEMPLATES TAB
// =============================================================================
function initTemplatesTab() {
    el.generateTemplateBtn?.addEventListener('click', handleGenerateTemplate);
    el.saveTemplateBtn?.addEventListener('click', handleSaveTemplate);
    el.refineTemplateBtn?.addEventListener('click', showTemplateRefine);
    el.closePreviewBtn?.addEventListener('click', closeTemplatePreview);
    el.submitRefineBtn?.addEventListener('click', handleRefineTemplate);
    el.cancelRefineBtn?.addEventListener('click', hideTemplateRefine);
}

async function loadTemplates() {
    try {
        const response = await fetch(`${API_BASE}/templates/?language=${i18n.currentLang}`);
        const data = await response.json();

        state.templates = data.templates || [];
        renderTemplatesGrid();
    } catch (error) {
        console.error('Failed to load templates:', error);
        el.templatesGrid.innerHTML = `<p class="empty-state">${i18n.t('templates_load_error')}</p>`;
    }
}

function renderTemplatesGrid() {
    if (!el.templatesGrid) return;

    if (state.templates.length === 0) {
        el.templatesGrid.innerHTML = `<p class="empty-state">${i18n.t('no_templates')}</p>`;
        return;
    }

    el.templatesGrid.innerHTML = state.templates.map(t => `
        <div class="template-card ${t.builtin ? 'builtin' : ''}" data-id="${t.id}">
            <div class="template-card-header">
                <span class="template-name">${t.name}</span>
                <span class="template-type">${t.note_type}</span>
            </div>
            <p class="template-desc">${t.description || ''}</p>
            <div class="template-card-footer">
                ${t.builtin ? '<span class="builtin-badge">Builtin</span>' : ''}
                <div class="template-card-actions">
                    <button class="icon-btn preview-btn" title="Vorschau">👁</button>
                    ${!t.builtin ? '<button class="icon-btn delete-btn" title="Löschen">🗑</button>' : ''}
                </div>
            </div>
        </div>
    `).join('');

    // Add event listeners
    el.templatesGrid.querySelectorAll('.template-card').forEach(card => {
        const id = card.dataset.id;

        card.querySelector('.preview-btn')?.addEventListener('click', (e) => {
            e.stopPropagation();
            previewTemplate(id);
        });

        card.querySelector('.delete-btn')?.addEventListener('click', (e) => {
            e.stopPropagation();
            deleteTemplate(id);
        });

        // Click on card to use as base for new note
        card.addEventListener('click', () => useTemplate(id));
    });
}

async function loadAvailableModels() {
    try {
        const response = await fetch(`${API_BASE}/models/`);
        if (!response.ok) {
            throw new Error('Could not load models');
        }

        const data = await response.json();
        const select = document.getElementById('templateModel');

        if (!select) return;

        // Clear loading option
        select.innerHTML = '';

        // Add models from API
        data.models.forEach(model => {
            const option = document.createElement('option');
            option.value = model.id;
            option.textContent = `${model.name}`;
            option.title = model.description;

            // Select default
            if (model.id === data.default_model) {
                option.selected = true;
            }

            select.appendChild(option);
        });

    } catch (error) {
        console.error('Error loading models:', error);

        // Fallback: Add default option
        const select = document.getElementById('templateModel');
        if (select) {
            select.innerHTML = '<option value="gpt-4.1" selected>GPT-4.1 (Standard)</option>';
        }
    }
}

async function handleGenerateTemplate() {
    const description = el.templateDescription?.value.trim();
    if (!description) {
        setStatus(i18n.t('status_please_enter_desc'), 'error');
        return;
    }

    const noteType = el.templateType?.value || 'general';
    const model = document.getElementById('templateModel')?.value || 'gpt-4.1';

    setStatus(i18n.t('status_generating_template'), 'loading');
    setButtonLoading(el.generateTemplateBtn, true);

    try {
        const response = await fetch(`${API_BASE}/templates/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                description,
                note_type: noteType,
                language: i18n.currentLang,
                model: model,
            }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || i18n.t('status_error'));
        }

        state.previewTemplate = data.template;
        showTemplatePreview(data.template, data.preview);
        setStatus(i18n.t('status_template_generated'), 'success');
    } catch (error) {
        console.error('Generate template error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    } finally {
        setButtonLoading(el.generateTemplateBtn, false);
    }
}

function showTemplatePreview(template, preview) {
    if (!el.templatePreview) return;

    el.templatePreview.hidden = false;
    el.previewName.value = template.name || '';
    el.previewDescription.value = template.description || '';

    // Show variables
    if (template.variables && template.variables.length > 0) {
        el.previewVariables.innerHTML = `<h4>${i18n.t('variables_title')}</h4><ul>` +
            template.variables.map(v => {
                const req = v.required ? ' <span class="required">*</span>' : '';
                const def = v.default ? ` (Default: ${v.default})` : '';
                return `<li><code>{{${v.name}}}</code>${req} - ${v.description || ''}${def}</li>`;
            }).join('') + '</ul>';
    } else {
        el.previewVariables.innerHTML = '';
    }

    // Show preview
    el.previewContent.textContent = preview || template.template;
}

function closeTemplatePreview() {
    el.templatePreview.hidden = true;
    el.templateRefine.hidden = true;
    state.previewTemplate = null;
}

async function handleSaveTemplate() {
    if (!state.previewTemplate) return;

    // Update with form values
    state.previewTemplate.name = el.previewName.value.trim() || state.previewTemplate.name;
    state.previewTemplate.description = el.previewDescription.value.trim() || state.previewTemplate.description;

    setStatus(i18n.t('status_saving_template'), 'loading');

    try {
        const response = await fetch(`${API_BASE}/templates/save`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ template: state.previewTemplate }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || i18n.t('status_error'));
        }

        closeTemplatePreview();
        el.templateDescription.value = '';
        loadTemplates();
        setStatus(i18n.t('status_template_saved'), 'success');
    } catch (error) {
        console.error('Save template error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    }
}

function showTemplateRefine() {
    if (!state.previewTemplate) return;
    el.templateRefine.hidden = false;
    el.refineFeedback.value = '';
    el.refineFeedback.focus();
}

function hideTemplateRefine() {
    el.templateRefine.hidden = true;
}

async function handleRefineTemplate() {
    if (!state.previewTemplate) return;

    const feedback = el.refineFeedback?.value.trim();
    if (!feedback) {
        setStatus(i18n.t('status_please_enter_feedback'), 'error');
        return;
    }

    setStatus(i18n.t('status_refining_template'), 'loading');

    try {
        const response = await fetch(`${API_BASE}/templates/refine`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                current_template: state.previewTemplate,
                feedback,
            }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || i18n.t('status_error'));
        }

        state.previewTemplate = data.template;
        showTemplatePreview(data.template, data.preview);
        hideTemplateRefine();
        setStatus(i18n.t('status_template_refined'), 'success');
    } catch (error) {
        console.error('Refine template error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    }
}

async function previewTemplate(templateId) {
    const template = state.templates.find(t => t.id === templateId);
    if (!template) return;

    state.previewTemplate = template;

    try {
        const response = await fetch(`${API_BASE}/templates/${templateId}`);
        const data = await response.json();

        showTemplatePreview(data.template, data.preview);
    } catch (error) {
        // Fallback: show without preview render
        showTemplatePreview(template, template.template);
    }
}

async function deleteTemplate(templateId) {
    if (!confirm(i18n.t('confirm_delete_template'))) return;

    try {
        const response = await fetch(`${API_BASE}/templates/${templateId}`, {
            method: 'DELETE',
        });

        if (response.ok) {
            loadTemplates();
            setStatus(i18n.t('status_template_deleted'), 'success');
        } else {
            const data = await response.json();
            throw new Error(data.detail || i18n.t('status_error'));
        }
    } catch (error) {
        console.error('Delete template error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    }
}

function useTemplate(templateId) {
    const template = state.templates.find(t => t.id === templateId);
    if (!template) return;

    // Set note type in create tab
    state.selectedType = template.note_type;
    document.querySelectorAll('.type-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.type === template.note_type);
    });

    // Switch to create tab
    switchTab('create');
    setStatus(`${i18n.t('status_template_selected')}: "${template.name}"`, 'success');
}

function setButtonLoading(btn, loading) {
    if (!btn) return;
    btn.disabled = loading;
    const text = btn.querySelector('.btn-text');
    const loader = btn.querySelector('.btn-loading');
    if (text) text.hidden = loading;
    if (loader) loader.hidden = !loading;
}

// =============================================================================
// BROWSE TAB
// =============================================================================
function initBrowseTab() {
    el.searchInput.addEventListener('input', debounce(handleSearch, 300));
}

async function loadRecentNotes() {
    try {
        const response = await fetch(`${API_BASE}/notes/`);
        const data = await response.json();

        if (data.notes && data.notes.length > 0) {
            el.recentNotes.innerHTML = data.notes.slice(0, 20).map(note => `
                <div class="recent-note-item" data-path="${note.path}">
                    <span class="name">${note.name}</span>
                    <span class="type">${note.type}</span>
                </div>
            `).join('');

            el.recentNotes.querySelectorAll('.recent-note-item').forEach(item => {
                item.addEventListener('click', () => loadNote(item.dataset.path));
            });
        } else {
            el.recentNotes.innerHTML = `<p class="empty-state">${i18n.t('no_notes_yet')}</p>`;
        }
    } catch (error) {
        console.error('Failed to load notes:', error);
    }
}

async function loadVaultStats() {
    try {
        const response = await fetch(`${API_BASE}/notes/stats`);
        const data = await response.json();

        el.vaultStats.innerHTML = `
            <div class="stats-row">
                <span class="stat"><strong>${data.total_notes || 0}</strong> ${i18n.t('notes')}</span>
                <span class="stat"><strong>${data.folders || 0}</strong> ${i18n.t('folders')}</span>
            </div>
        `;
    } catch (error) {
        console.error('Failed to load stats:', error);
    }
}

async function handleSearch() {
    const query = el.searchInput.value.trim();
    if (query.length < 2) {
        loadRecentNotes();
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/notes/search?q=${encodeURIComponent(query)}`);
        const data = await response.json();

        const results = [
            ...data.name_matches.map(path => ({ path, type: 'name' })),
            ...data.content_matches.map(m => ({ path: m.path, snippet: m.snippet, type: 'content' })),
        ];

        if (results.length > 0) {
            el.recentNotes.innerHTML = results.slice(0, 15).map(r => `
                <div class="recent-note-item" data-path="${r.path}">
                    <span class="name">${r.path.split('/').pop().replace('.md', '')}</span>
                    ${r.snippet ? `<span class="snippet">${r.snippet}</span>` : ''}
                    <span class="type">${r.type}</span>
                </div>
            `).join('');

            el.recentNotes.querySelectorAll('.recent-note-item').forEach(item => {
                item.addEventListener('click', () => loadNote(item.dataset.path));
            });
        } else {
            el.recentNotes.innerHTML = `<p class="empty-state">${i18n.t('no_results')}</p>`;
        }
    } catch (error) {
        console.error('Search failed:', error);
    }
}

async function loadNote(path) {
    // Open note in modal with rendered markdown
    NoteViewer.open(path);
}

// =============================================================================
// SYNC
// =============================================================================
function initSync() {
    el.syncBtn.addEventListener('click', handleSync);

    // GitHub Modal event listeners
    el.githubModalBackdrop?.addEventListener('click', closeGitHubModal);
    el.githubModalClose?.addEventListener('click', closeGitHubModal);
    el.githubCancelBtn?.addEventListener('click', closeGitHubModal);
    el.githubConnectBtn?.addEventListener('click', handleGitHubConnect);

    // ESC to close GitHub modal
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && el.githubModal && !el.githubModal.hidden) {
            closeGitHubModal();
        }
    });
}

async function checkSyncStatus() {
    try {
        const response = await fetch(`${API_BASE}/sync/status`);
        const data = await response.json();

        if (data.has_remote) {
            el.syncText.textContent = data.has_changes ? i18n.t('unsynced_changes') : i18n.t('synchronized');
        } else {
            el.syncText.textContent = i18n.t('no_remote');
        }
    } catch (error) {
        el.syncText.textContent = i18n.t('offline');
    }
}

async function handleSync() {
    // First check if remote is configured
    try {
        const statusResponse = await fetch(`${API_BASE}/sync/status`);
        const status = await statusResponse.json();

        if (!status.has_remote) {
            openGitHubModal();
            return;
        }
    } catch (error) {
        console.error('Status check error:', error);
        // Continue with sync attempt even if status check fails
    }

    setStatus(i18n.t('status_syncing'), 'loading');
    el.syncBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/sync/push`, { method: 'POST' });

        if (response.ok) {
            el.syncText.textContent = i18n.t('synchronized');
            setStatus(i18n.t('status_synced'), 'success');
        } else {
            const data = await response.json();
            throw new Error(data.detail || i18n.t('status_error'));
        }
    } catch (error) {
        console.error('Sync error:', error);
        setStatus(`${i18n.t('status_sync_error')} ${error.message}`, 'error');
    } finally {
        el.syncBtn.disabled = false;
    }
}

function openGitHubModal() {
    if (el.githubModal) {
        el.githubModal.hidden = false;
        el.githubRepoUrl.value = '';
        el.githubRepoUrl.focus();
        document.body.style.overflow = 'hidden';
    }
}

function closeGitHubModal() {
    if (el.githubModal) {
        el.githubModal.hidden = true;
        document.body.style.overflow = '';
    }
}

async function handleGitHubConnect() {
    const url = el.githubRepoUrl.value.trim();
    if (!url) {
        setStatus(i18n.t('status_please_enter_repo'), 'error');
        return;
    }

    setStatus(i18n.t('status_connecting_github'), 'loading');
    el.githubConnectBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/sync/setup-remote`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ remote_url: url })
        });

        if (response.ok) {
            closeGitHubModal();
            checkSyncStatus();
            setStatus(i18n.t('status_github_connected'), 'success');
        } else {
            const data = await response.json();
            throw new Error(data.detail || i18n.t('status_error'));
        }
    } catch (error) {
        console.error('GitHub connect error:', error);
        setStatus(`${i18n.t('status_error')} ${error.message}`, 'error');
    } finally {
        el.githubConnectBtn.disabled = false;
    }
}

// =============================================================================
// UTILITIES
// =============================================================================
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Service Worker Registration (for PWA)
if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/static/sw.js').catch(() => {
        // Service worker registration failed, app still works
    });
}
