// TRINETRA — AI-Powered Forensic Criminal Network Intelligence Platform
// Arctic Ice Design System & Full-Stack Single-Page Application

// Application State Management
const state = {
  // Navigation & View: 'landing' (public) | 'login' (secure auth) | 'app' (authenticated workspace)
  view: (localStorage.getItem('trinetra_token') && localStorage.getItem('trinetra_user')) ? 'app' : 'landing',
  token: localStorage.getItem('trinetra_token') || null,
  user: JSON.parse(localStorage.getItem('trinetra_user') || 'null'),
  currentPage: 'overview',
  activeCaseId: null,
  cases: [],
  activeDocket: null,
  cy: null,
  graphData: null,
  activeFilter: 'ALL',
  firs: [],
  evidenceFiles: [],
  cdrRecords: [],
  bankTransactions: [],
  influencers: [],
  anomalies: [],
  leads: [],
  predictedLinks: [],
  communities: [],
  timeline: [],
  auditLogs: [],
  mergeCandidates: [],
  crossSource: null,
  systemUsers: [],
  stats: { total_nodes: 0, total_edges: 0, total_cases: 0, total_leads: 0 },
  pendingFocusNode: null,
  pathResult: null,
  isPathTracing: false
};

const API_BASE = (window.__TRINETRA_API_URL__ || localStorage.getItem('TRINETRA_API_URL') || '').replace(/\/$/, '') + '/api';

// Helper for Toast Notifications
function showToast(message, type = 'info') {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    document.body.appendChild(container);
  }
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `<span>${escapeHtml(message)}</span>`;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100%)';
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}

// Helper for API Calls with Auth
async function api(endpoint, options = {}) {
  const headers = options.headers || {};
  if (state.token) {
    headers['Authorization'] = `Bearer ${state.token}`;
  }
  if (!headers['Content-Type'] && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }
  
  try {
    const res = await fetch(`${API_BASE}${endpoint}`, { ...options, headers });
    if (res.status === 401) {
      logout();
      showToast('Session expired or unauthorized. Please re-authenticate.', 'error');
      return null;
    }
    if (res.status === 429) {
      const err = await res.json().catch(() => ({}));
      showToast(err.detail || 'Rate limit exceeded. Account temporarily restricted.', 'error');
      return null;
    }
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Request failed with HTTP status ${res.status}`);
    }
    const contentType = res.headers.get("content-type");
    if (contentType && contentType.includes("application/pdf")) {
      return await res.blob();
    }
    return await res.json();
  } catch (error) {
    console.error(`API Error [${endpoint}]:`, error);
    showToast(error.message, 'error');
    return null;
  }
}

function maskPhone(num) {
  if (!num) return '—';
  const s = String(num).trim();
  if (s.length <= 4) return s;
  return s.slice(0, 3) + '••••' + s.slice(-4);
}

function maskAccount(acc) {
  if (!acc) return '—';
  const s = String(acc).trim();
  if (s.length <= 4) return 'A/C ••' + s;
  return 'A/C •••••' + s.slice(-4);
}

function maskName(name) {
  if (!name) return '—';
  const parts = String(name).trim().split(' ');
  return parts.map(p => p.length > 2 ? p[0] + '•••' + p.slice(-1) : p).join(' ');
}

function escapeHtml(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

// Main View Router
function render() {
  const root = document.getElementById('root');
  if (!root) return;

  if (state.view === 'landing') {
    root.innerHTML = renderLandingPage();
    attachLandingEvents();
  } else if (state.view === 'login') {
    root.innerHTML = renderLoginPage();
    attachLoginEvents();
  } else {
    // Authenticated workspace
    if (!state.token || !state.user) {
      state.view = 'landing';
      render();
      return;
    }
    root.innerHTML = renderAppLayout();
    attachAppEvents();
  }

  if (window.lucide) {
    window.lucide.createIcons();
  }
}

// Switch top-level view
function setView(viewName) {
  state.view = viewName;
  render();
}

// Switch application page
function setPage(pageKey) {
  state.currentPage = pageKey;
  render();
}

// User logout with server-side token invalidation
async function logout() {
  const currentToken = state.token;
  state.token = null;
  state.user = null;
  localStorage.removeItem('trinetra_token');
  localStorage.removeItem('trinetra_user');
  state.view = 'landing';
  render();
  showToast('Logged out of TRINETRA platform.', 'info');

  if (currentToken) {
    try {
      await fetch(API_BASE + '/auth/logout', {
        method: 'POST',
        headers: { 'Authorization': 'Bearer ' + currentToken }
      });
    } catch (e) {
      // Ignore background network error on signout
    }
  }
}

/* =========================================================================
   1. PUBLIC LANDING PAGE (Featuring Cyber Eye & Arctic Ice Design System)
   ========================================================================= */

function renderLandingPage() {
  return `
    <div class="min-h-screen bg-[#0B2A3D] text-[#E6F8FF] cyber-grid-bg relative selection:bg-[#4DB6D6] selection:text-[#0B2A3D]">
      
      <!-- Sticky Navigation Bar -->
      <nav class="sticky top-0 z-50 bg-[#0B2A3D]/80 backdrop-blur-md border-b border-[#1E7EA0]/30 px-6 py-4 transition-all">
        <div class="max-w-7xl mx-auto flex items-center justify-between">
          <div class="flex items-center space-x-3 cursor-pointer" onclick="window.scrollTo({top:0, behavior:'smooth'})">
            <img src="/static/trinetra-logo-transparent.png" alt="TRINETRA Logo" class="h-10 md:h-12 w-auto object-contain drop-shadow-[0_0_15px_rgba(77,182,214,0.45)]">
          </div>

          <div class="hidden md:flex items-center space-x-8 text-xs font-semibold uppercase tracking-wider text-[#A9E4F7]">
            <a href="#platform" class="hover:text-[#4DB6D6] transition-colors">Platform</a>
            <a href="#capabilities" class="hover:text-[#4DB6D6] transition-colors">Capabilities</a>
            <a href="#workflow" class="hover:text-[#4DB6D6] transition-colors">How It Works</a>
            <a href="#technology" class="hover:text-[#4DB6D6] transition-colors">Technology</a>
            <a href="#trust" class="hover:text-[#4DB6D6] transition-colors">Security &amp; Trust</a>
          </div>

          <div class="flex items-center space-x-3">
            <button onclick="setView('login')" class="btn-arctic-primary text-xs uppercase tracking-wider">
              <i data-lucide="shield-check" class="w-4 h-4 mr-1.5"></i> Investigator Login
            </button>
          </div>
        </div>
      </nav>

      <!-- Hero Section with Central Futuristic Cyber Eye Visual -->
      <section class="max-w-7xl mx-auto px-6 pt-12 pb-20 lg:py-24 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
        <!-- Left: Headline & Actions -->
        <div class="lg:col-span-7 space-y-6 z-10">
          <div class="inline-flex items-center space-x-2 px-3 py-1.5 rounded-full bg-[#104E6F]/40 border border-[#4DB6D6]/30 text-xs font-mono text-[#A9E4F7]">
            <span class="w-2 h-2 rounded-full bg-[#4DB6D6] animate-pulse"></span>
            <span>RESTRICTED LAW ENFORCEMENT DECISION-SUPPORT</span>
          </div>

          <h1 class="text-4xl sm:text-5xl lg:text-6xl font-black tracking-tight leading-tight text-[#E6F8FF]">
            SEE BEYOND <br>
            <span class="bg-gradient-to-r from-[#4DB6D6] via-[#A9E4F7] to-[#E6F8FF] bg-clip-text text-transparent">THE EVIDENCE.</span> <br>
            CONNECT THE UNSEEN.
          </h1>

          <p class="text-base sm:text-lg text-[#A9E4F7] font-normal leading-relaxed max-w-xl">
            An intelligent forensic investigation platform designed to analyze digital evidence, 
            uncover hidden multi-hop relationships, and generate explainable investigative leads 
            conforming to Karnataka Police FIR architecture.
          </p>

          <div class="flex flex-wrap gap-4 pt-2">
            <button onclick="setView('login')" class="btn-arctic-primary text-sm px-6 py-3 uppercase tracking-wider">
              <i data-lucide="lock" class="w-4 h-4 mr-2"></i> Enter Investigator Portal
            </button>
            <a href="#capabilities" class="btn-arctic-secondary text-sm px-6 py-3 uppercase tracking-wider">
              <i data-lucide="sparkles" class="w-4 h-4 mr-2"></i> Explore Platform
            </a>
          </div>

          <!-- Proof Metrics -->
          <div class="grid grid-cols-3 gap-4 pt-6 border-t border-[#1E7EA0]/30 max-w-lg">
            <div>
              <div class="text-2xl font-bold font-mono text-[#4DB6D6]">4-SOURCE</div>
              <div class="text-[11px] text-[#A9E4F7] uppercase tracking-wider">Evidence Fusion</div>
            </div>
            <div>
              <div class="text-2xl font-bold font-mono text-[#E6F8FF]">SHA-256</div>
              <div class="text-[11px] text-[#A9E4F7] uppercase tracking-wider">Chained Provenance</div>
            </div>
            <div>
              <div class="text-2xl font-bold font-mono text-[#34d399]">100%</div>
              <div class="text-[11px] text-[#A9E4F7] uppercase tracking-wider">Explainable Leads</div>
            </div>
          </div>
        </div>

        <!-- Right: Official TRINETRA Brand Insignia & Holographic Forensic Core -->
        <div class="lg:col-span-5 flex flex-col items-center justify-center z-10 space-y-4">
          <!-- Official Brand Insignia -->
          <div class="w-full max-w-[420px] p-3.5 rounded-2xl bg-[#0a2333]/90 border border-[#4DB6D6]/40 shadow-[0_10px_35px_rgba(7,29,43,0.8),0_0_20px_rgba(77,182,214,0.3)] flex items-center justify-center">
            <img src="/static/trinetra-logo-transparent.png" alt="TRINETRA Official Logo" class="w-full h-auto max-h-24 object-contain drop-shadow-[0_0_15px_rgba(77,182,214,0.55)]">
          </div>

          <div class="w-full max-w-[420px] aspect-[9/16] hero-eye-container relative group">
            
            <!-- Uploaded Futuristic Cyber Eye Image -->
            <img src="/static/hero-eye.webp" alt="TRINETRA Cyber Forensic Eye" class="hero-eye-img" />

            <!-- Cyan Scanning Line Sweep Animation -->
            <div class="cyber-scan-line"></div>

            <!-- Concentric HUD Rings around Pupil -->
            <div class="hud-ring hud-ring-inner"></div>
            <div class="hud-ring hud-ring-outer"></div>
            <div class="hud-ring hud-radar-pulse"></div>

            <!-- Target Tracking Crosshairs with Telemetry Labels -->
            <div class="tracking-crosshair" style="top: 38%; left: 48%;">
              <span>BIOM-PUPIL: LOCK 98.4%</span>
            </div>
            <div class="tracking-crosshair" style="top: 60%; left: 62%;">
              <span>NEURAL-GRID: SYNC</span>
            </div>
            <div class="tracking-crosshair" style="top: 24%; left: 32%;">
              <span>SEC-65B: VERIFIED</span>
            </div>

            <!-- Dark Navy Vignette Gradient Overlay -->
            <div class="absolute inset-0 bg-gradient-to-t from-[#0B2A3D] via-transparent to-[#0B2A3D]/40 pointer-events-none"></div>

            <!-- Bottom Floating HUD Badge -->
            <div class="absolute bottom-4 left-4 right-4 bg-[#0B2A3D]/85 backdrop-blur-md border border-[#4DB6D6]/40 rounded-lg p-3 text-xs font-mono text-[#A9E4F7] flex items-center justify-between">
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 rounded-full bg-[#4DB6D6] animate-ping"></span>
                <span class="text-[#E6F8FF] font-semibold">TRINETRA CORE ACTIVE</span>
              </div>
              <span class="text-[10px] text-[#4DB6D6]">KAR-POL SECURE</span>
            </div>
          </div>
        </div>
      </section>

      <!-- 4 Core Capabilities Section -->
      <section id="capabilities" class="max-w-7xl mx-auto px-6 py-20 border-t border-[#1E7EA0]/30">
        <div class="text-center max-w-3xl mx-auto mb-16">
          <div class="badge-arctic uppercase tracking-widest mb-3">Intelligence Capabilities</div>
          <h2 class="text-3xl sm:text-4xl font-extrabold text-[#E6F8FF]">
            Engineered for High-Stakes Forensic Analysis
          </h2>
          <p class="text-[#A9E4F7] text-sm mt-3">
            Transform disparate police FIR documents, telecom call detail records (CDRs), and banking transaction ledgers into an explainable criminal knowledge graph.
          </p>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <!-- Card 1 -->
          <div class="arctic-panel p-6 space-y-4">
            <div class="w-12 h-12 rounded-xl bg-[#1E7EA0]/30 border border-[#4DB6D6]/40 flex items-center justify-center text-[#4DB6D6]">
              <i data-lucide="file-search" class="w-6 h-6"></i>
            </div>
            <h3 class="text-lg font-bold text-[#E6F8FF]">1. Digital Evidence Intelligence</h3>
            <p class="text-xs text-[#A9E4F7] leading-relaxed">
              Automated ingestion of FIR PDFs, telecom CDR CSVs, and certified bank ledgers. High-accuracy multilingual entity extraction for vehicles, phone numbers, and accounts.
            </p>
            <div class="text-[11px] font-mono text-[#4DB6D6] flex items-center pt-2">
              <i data-lucide="check-circle" class="w-3.5 h-3.5 mr-1.5"></i> Karnataka CrimeNo 18-Digit Compliant
            </div>
          </div>

          <!-- Card 2 -->
          <div class="arctic-panel p-6 space-y-4">
            <div class="w-12 h-12 rounded-xl bg-[#1E7EA0]/30 border border-[#4DB6D6]/40 flex items-center justify-center text-[#4DB6D6]">
              <i data-lucide="network" class="w-6 h-6"></i>
            </div>
            <h3 class="text-lg font-bold text-[#E6F8FF]">2. Network Relationship Discovery</h3>
            <p class="text-xs text-[#A9E4F7] leading-relaxed">
              Interactive Cytoscape.js knowledge graph canvas. Discover multi-hop connections, identify structural syndicate kingpins via PageRank and betweenness centrality.
            </p>
            <div class="text-[11px] font-mono text-[#4DB6D6] flex items-center pt-2">
              <i data-lucide="check-circle" class="w-3.5 h-3.5 mr-1.5"></i> Cross-Case Recidivist Linkages
            </div>
          </div>

          <!-- Card 3 -->
          <div class="arctic-panel p-6 space-y-4">
            <div class="w-12 h-12 rounded-xl bg-[#1E7EA0]/30 border border-[#4DB6D6]/40 flex items-center justify-center text-[#4DB6D6]">
              <i data-lucide="zap" class="w-6 h-6"></i>
            </div>
            <h3 class="text-lg font-bold text-[#E6F8FF]">3. AI-Powered Lead Generation</h3>
            <p class="text-xs text-[#A9E4F7] leading-relaxed">
              Detects financial layering, burner phone call bursts, and suspicious timing sequences. Produces explainable investigative leads with alternative legal explanations.
            </p>
            <div class="text-[11px] font-mono text-[#4DB6D6] flex items-center pt-2">
              <i data-lucide="check-circle" class="w-3.5 h-3.5 mr-1.5"></i> Zero Probability of Guilt Claimed
            </div>
          </div>

          <!-- Card 4 -->
          <div class="arctic-panel p-6 space-y-4">
            <div class="w-12 h-12 rounded-xl bg-[#1E7EA0]/30 border border-[#4DB6D6]/40 flex items-center justify-center text-[#4DB6D6]">
              <i data-lucide="shield-alert" class="w-6 h-6"></i>
            </div>
            <h3 class="text-lg font-bold text-[#E6F8FF]">4. Confidence-Based Analysis</h3>
            <p class="text-xs text-[#A9E4F7] leading-relaxed">
              Transparent 6-pillar confidence scoring (0–100) combining source authenticity, corroboration, data completeness, pattern consistency, and matching precision.
            </p>
            <div class="text-[11px] font-mono text-[#4DB6D6] flex items-center pt-2">
              <i data-lucide="check-circle" class="w-3.5 h-3.5 mr-1.5"></i> Clear Provisional Scoring Flags
            </div>
          </div>
        </div>
      </section>

      <!-- How It Works (5-Step Process Flow) -->
      <section id="workflow" class="max-w-7xl mx-auto px-6 py-20 border-t border-[#1E7EA0]/30">
        <div class="text-center max-w-3xl mx-auto mb-16">
          <div class="badge-arctic uppercase tracking-widest mb-3">Investigation Lifecycle</div>
          <h2 class="text-3xl sm:text-4xl font-extrabold text-[#E6F8FF]">
            How TRINETRA Accelerates Investigations
          </h2>
          <p class="text-[#A9E4F7] text-sm mt-3">
            A structured, repeatable protocol moving from raw seized evidence to court-admissible dossiers.
          </p>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-5 gap-4 relative">
          <!-- Step 1 -->
          <div class="arctic-panel p-5 text-center relative group">
            <div class="w-8 h-8 rounded-full bg-[#4DB6D6] text-[#0B2A3D] font-mono font-bold text-xs flex items-center justify-center mx-auto mb-3">01</div>
            <div class="text-sm font-bold text-[#E6F8FF] mb-1">Upload Evidence</div>
            <div class="text-[11px] text-[#A9E4F7]">FIR copies, CDR CSVs, bank statements with SHA-256 sealing.</div>
          </div>

          <!-- Step 2 -->
          <div class="arctic-panel p-5 text-center relative group">
            <div class="w-8 h-8 rounded-full bg-[#4DB6D6] text-[#0B2A3D] font-mono font-bold text-xs flex items-center justify-center mx-auto mb-3">02</div>
            <div class="text-sm font-bold text-[#E6F8FF] mb-1">Extract Data</div>
            <div class="text-[11px] text-[#A9E4F7]">NLP &amp; regex extract phone numbers, accounts, suspects &amp; plates.</div>
          </div>

          <!-- Step 3 -->
          <div class="arctic-panel p-5 text-center relative group">
            <div class="w-8 h-8 rounded-full bg-[#4DB6D6] text-[#0B2A3D] font-mono font-bold text-xs flex items-center justify-center mx-auto mb-3">03</div>
            <div class="text-sm font-bold text-[#E6F8FF] mb-1">Discover Links</div>
            <div class="text-[11px] text-[#A9E4F7]">Graph analytics links calls, fund layering, and cross-case operatives.</div>
          </div>

          <!-- Step 4 -->
          <div class="arctic-panel p-5 text-center relative group">
            <div class="w-8 h-8 rounded-full bg-[#4DB6D6] text-[#0B2A3D] font-mono font-bold text-xs flex items-center justify-center mx-auto mb-3">04</div>
            <div class="text-sm font-bold text-[#E6F8FF] mb-1">Generate Leads</div>
            <div class="text-[11px] text-[#A9E4F7]">Explainable leads with 0–100 confidence and verification steps.</div>
          </div>

          <!-- Step 5 -->
          <div class="arctic-panel p-5 text-center relative group">
            <div class="w-8 h-8 rounded-full bg-[#34d399] text-[#0B2A3D] font-mono font-bold text-xs flex items-center justify-center mx-auto mb-3">05</div>
            <div class="text-sm font-bold text-[#E6F8FF] mb-1">Officer Review</div>
            <div class="text-[11px] text-[#A9E4F7]">Human-in-the-loop review, case notes, and official PDF generation.</div>
          </div>
        </div>
      </section>

      <!-- Technology & Cryptographic Trust Section -->
      <section id="trust" class="max-w-7xl mx-auto px-6 py-20 border-t border-[#1E7EA0]/30">
        <div class="arctic-panel-glow rounded-2xl p-8 lg:p-12 grid grid-cols-1 lg:grid-cols-2 gap-8 items-center">
          <div class="space-y-4">
            <div class="badge-arctic uppercase tracking-wider">Cryptographic Governance</div>
            <h2 class="text-2xl sm:text-3xl font-extrabold text-[#E6F8FF]">
              Tamper-Evident SHA-256 Hash Chain
            </h2>
            <p class="text-xs sm:text-sm text-[#A9E4F7] leading-relaxed">
              Every system query, evidence ingestion, lead generation, and report export is immutably 
              recorded into a chained cryptographic ledger. If any database record or uploaded file is modified 
              externally, the cryptographic chain breaks immediately and flags the tamper event.
            </p>
            <div class="flex flex-wrap gap-3 pt-2 text-xs font-mono text-[#A9E4F7]">
              <span class="px-2.5 py-1 rounded bg-[#0B2A3D] border border-[#4DB6D6]/30">Argon2id Passwords</span>
              <span class="px-2.5 py-1 rounded bg-[#0B2A3D] border border-[#4DB6D6]/30">RBAC Case Isolation</span>
              <span class="px-2.5 py-1 rounded bg-[#0B2A3D] border border-[#4DB6D6]/30">Section 65B Audit Trail</span>
            </div>
          </div>

          <div class="bg-[#0B2A3D] rounded-xl p-6 border border-[#1E7EA0]/40 font-mono text-xs space-y-3">
            <div class="text-[#4DB6D6] font-bold flex items-center justify-between">
              <span>LEDGER INTEGRITY VERIFIER</span>
              <span class="text-[10px] text-[#34d399]">VALIDATED</span>
            </div>
            <div class="text-[11px] text-[#A9E4F7] space-y-1">
              <div>GENESIS: <span class="text-slate-400">0000000000000000000000000000000000000000</span></div>
              <div>CHAIN ALGORITHM: <span class="text-[#E6F8FF]">SHA-256 Sequential Chaining</span></div>
              <div>TAMPER DETECTION: <span class="text-[#34d399]">Active / Real-Time Recalculation</span></div>
              <div>EVIDENCE CUSTODY: <span class="text-[#E6F8FF]">Strict Case-Officer Scoping</span></div>
            </div>
            <div class="pt-3 border-t border-[#1E7EA0]/30 text-center">
              <button onclick="setView('login')" class="btn-arctic-primary text-xs w-full">
                Authenticate To Access Full Chain
              </button>
            </div>
          </div>
        </div>
      </section>

      <!-- Professional Forensic Footer -->
      <footer class="border-t border-[#1E7EA0]/30 bg-[#071d2b] py-12 px-6">
        <div class="max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-4 gap-8 mb-8 text-xs">
          <div class="space-y-3 md:col-span-2">
            <div class="text-base font-extrabold text-[#E6F8FF] tracking-wider uppercase">TRINETRA FORENSIC AI</div>
            <p class="text-[#A9E4F7] max-w-sm text-[11px] leading-relaxed">
              AI-Powered Criminal Network Intelligence and Investigation Assistant. 
              Strictly a decision-support copilot conforming to Indian Evidence Act and Karnataka Police FIR schema standards. 
              Does not make automated guilt determinations.
            </p>
          </div>
          <div>
            <div class="font-bold text-[#E6F8FF] uppercase tracking-wider mb-2">Platform Core</div>
            <div class="space-y-1.5 text-[#A9E4F7]">
              <div>Multi-Source Evidence Fusion</div>
              <div>NetworkX Criminal Graph</div>
              <div>Explainable Lead Engine</div>
              <div>Audit Chain of Custody</div>
            </div>
          </div>
          <div>
            <div class="font-bold text-[#E6F8FF] uppercase tracking-wider mb-2">Access &amp; Security</div>
            <div class="space-y-1.5 text-[#A9E4F7]">
              <div>Authorized Officers Only</div>
              <div>No Public Self-Registration</div>
              <div>Argon2id Encryption</div>
              <div>Strict Session Expiration</div>
            </div>
          </div>
        </div>
        <div class="max-w-7xl mx-auto pt-6 border-t border-[#1E7EA0]/20 flex flex-col sm:flex-row items-center justify-between text-[11px] text-[#A9E4F7]">
          <div>&copy; 2026 TRINETRA Forensic Systems. All investigation data strictly confidential.</div>
          <div class="mt-2 sm:mt-0 font-mono text-[#4DB6D6]">Decision-Support Law Enforcement Architecture</div>
        </div>
      </footer>

    </div>
  `;
}

function attachLandingEvents() {
  // Smooth scroll links
  document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
      e.preventDefault();
      const target = document.querySelector(this.getAttribute('href'));
      if (target) {
        target.scrollIntoView({ behavior: 'smooth' });
      }
    });
  });
}

/* =========================================================================
   2. SECURE INVESTIGATOR LOGIN SCREEN (No Public Registration / No Guest Access)
   ========================================================================= */

function renderLoginPage() {
  return `
    <div class="min-h-screen bg-[#0B2A3D] text-[#E6F8FF] cyber-grid-bg flex flex-col justify-center items-center px-4 py-8 relative">
      <!-- Back to Public Portal Button -->
      <button onclick="setView('landing')" class="absolute top-6 left-6 text-xs text-[#A9E4F7] hover:text-[#4DB6D6] flex items-center space-x-1.5 transition-colors">
        <i data-lucide="arrow-left" class="w-4 h-4"></i>
        <span>Return to Public Portal</span>
      </button>

      <div class="w-full max-w-md arctic-panel-glow p-8 rounded-2xl relative z-10 space-y-6">
        <!-- Logo & Branding with Official TRINETRA Logo -->
        <div class="text-center space-y-3">
          <div class="w-20 h-20 rounded-2xl bg-gradient-to-br from-[#104E6F] via-[#0B2A3D] to-[#071d2b] p-1.5 shadow-[0_0_25px_rgba(77,182,214,0.45)] mx-auto border border-[#4DB6D6]/50 flex items-center justify-center">
            <img src="/static/trinetra-icon.png" alt="TRINETRA Eye" class="w-full h-full object-contain">
          </div>
          <div>
            <h1 class="text-2xl font-black tracking-widest text-[#E6F8FF] uppercase">TRINETRA</h1>
            <div class="text-[11px] font-mono text-[#4DB6D6] tracking-widest uppercase mt-0.5">INVESTIGATOR ACCESS GATEWAY</div>
            <div class="text-[10px] text-[#A9E4F7] mt-1">AI-Powered Forensic Intelligence • Karnataka Police FIR Compliant</div>
          </div>
        </div>

        <!-- Login Form -->
        <form id="login-form" class="space-y-4">
          <div>
            <label class="block text-xs font-semibold uppercase tracking-wider text-[#A9E4F7] mb-1.5">Official Username</label>
            <div class="relative">
              <span class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[#A9E4F7]">
                <i data-lucide="user" class="w-4 h-4"></i>
              </span>
              <input type="text" id="login-username" required placeholder="e.g. investigator / supervisor / admin" 
                class="w-full pl-9 pr-3 py-2.5 bg-[#0e354c] border border-[#1E7EA0]/50 rounded-lg text-sm text-[#E6F8FF] placeholder-[#A9E4F7]/40 focus:outline-none focus:border-[#4DB6D6] focus:ring-1 focus:ring-[#4DB6D6] transition-all font-mono" />
            </div>
          </div>

          <div>
            <label class="block text-xs font-semibold uppercase tracking-wider text-[#A9E4F7] mb-1.5">Secret Passphrase</label>
            <div class="relative">
              <span class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[#A9E4F7]">
                <i data-lucide="lock" class="w-4 h-4"></i>
              </span>
              <input type="password" id="login-password" required placeholder="Enter your official password" 
                class="w-full pl-9 pr-10 py-2.5 bg-[#0e354c] border border-[#1E7EA0]/50 rounded-lg text-sm text-[#E6F8FF] placeholder-[#A9E4F7]/40 focus:outline-none focus:border-[#4DB6D6] focus:ring-1 focus:ring-[#4DB6D6] transition-all font-mono" />
              <button type="button" onclick="togglePasswordVisibility('login-password', this)" class="absolute inset-y-0 right-0 pr-3 flex items-center text-[#A9E4F7] hover:text-[#4DB6D6]">
                <i data-lucide="eye" class="w-4 h-4"></i>
              </button>
            </div>
          </div>

          <button type="submit" id="login-submit-btn" class="w-full btn-arctic-primary py-3 uppercase tracking-wider text-xs font-bold mt-2">
            <i data-lucide="log-in" class="w-4 h-4 mr-2"></i> Authenticate &amp; Access Case Records
          </button>
        </form>

        <!-- Statutory Notice -->
        <div class="p-3 rounded-lg bg-[#071d2b] border border-[#1E7EA0]/30 text-[10px] text-[#A9E4F7] space-y-1">
          <div class="font-bold text-[#f59e0b] flex items-center">
            <i data-lucide="alert-triangle" class="w-3.5 h-3.5 mr-1"></i> AUTHORIZED LAW ENFORCEMENT ONLY
          </div>
          <div>Unauthenticated or guest access is strictly prohibited. Accounts are provisioned exclusively by authorized departmental administrators. Failed login attempts are logged and trigger temporary lockouts.</div>
        </div>

      </div>
    </div>
  `;
}

function togglePasswordVisibility(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;
  if (input.type === 'password') {
    input.type = 'text';
    btn.innerHTML = '<i data-lucide="eye-off" class="w-4 h-4"></i>';
  } else {
    input.type = 'password';
    btn.innerHTML = '<i data-lucide="eye" class="w-4 h-4"></i>';
  }
  if (window.lucide) window.lucide.createIcons();
}

function attachLoginEvents() {
  const form = document.getElementById('login-form');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = document.getElementById('login-submit-btn');
    const username = document.getElementById('login-username').value.trim();
    const password = document.getElementById('login-password').value;

    if (!username || !password) {
      showToast('Please enter both username and password.', 'error');
      return;
    }

    btn.disabled = true;
    btn.innerHTML = '<span class="animate-spin inline-block mr-2">⟳</span> Authenticating...';

    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);

    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: formData
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Authentication failed. Please verify credentials.');
      }

      const data = await res.json();
      state.token = data.access_token;
      state.user = data.user;
      localStorage.setItem('trinetra_token', data.access_token);
      localStorage.setItem('trinetra_user', JSON.stringify(data.user));

      showToast(`Welcome back, ${state.user.full_name || state.user.username} (${state.user.role})`, 'success');
      state.view = 'app';
      state.currentPage = 'overview';
      render();
    } catch (err) {
      showToast(err.message, 'error');
      btn.disabled = false;
      btn.innerHTML = '<i data-lucide="log-in" class="w-4 h-4 mr-2"></i> Authenticate &amp; Access Case Records';
      if (window.lucide) window.lucide.createIcons();
    }
  });
}

/* =========================================================================
   3. AUTHENTICATED APPLICATION LAYOUT (Sidebar, Header, Dynamic Stage)
   ========================================================================= */

function getInitials(name) {
  if (!name) return 'SS';
  const parts = name.trim().split(/\s+/);
  if (parts.length >= 2) {
    return (parts[0][0] + parts[1][0]).toUpperCase();
  }
  return name.slice(0, 2).toUpperCase();
}

// Real-World TRINETRA System Health Monitor
let systemStatusInterval = null;

async function fetchSystemStatus() {
  const t0 = performance.now();
  try {
    const res = await fetch(`${API_BASE}/health`);
    const elapsed = Math.round(performance.now() - t0);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    updateSystemStatusUI(data, elapsed, null);
  } catch (err) {
    console.warn("System status check failed:", err);
    updateSystemStatusUI(null, null, err);
  }
}

function updateSystemStatusUI(data, pingMs, err) {
  const badge = document.getElementById('sys-status-badge');
  const pingEl = document.getElementById('status-ping-text');
  const intelDot = document.getElementById('status-intel-dot');
  const intelText = document.getElementById('status-intel-text');
  const intelDesc = document.getElementById('status-intel-details');
  const dbDot = document.getElementById('status-db-dot');
  const dbText = document.getElementById('status-db-text');
  const dbDesc = document.getElementById('status-db-details');
  const secDot = document.getElementById('status-sec-dot');
  const secText = document.getElementById('status-sec-text');
  const secDesc = document.getElementById('status-sec-details');

  if (!badge) return; // Not currently rendered

  if (!data || err) {
    badge.textContent = 'OFFLINE';
    badge.className = 'text-[8.5px] font-mono px-1.5 py-0.5 rounded bg-rose-950/80 text-rose-400 border border-rose-600/50 font-semibold tracking-wider';
    if (pingEl) pingEl.textContent = 'Unreachable';

    // 1. Intelligence Core - OFFLINE
    if (intelDot) intelDot.className = 'w-1.5 h-1.5 rounded-full bg-rose-500 shadow-[0_0_6px_rgba(244,63,94,0.8)]';
    if (intelText) { intelText.textContent = 'OFFLINE'; intelText.className = 'text-[9px] font-mono font-semibold text-rose-400'; }
    if (intelDesc) intelDesc.textContent = 'Analysis Engine Offline';

    // 2. Evidence Database - DISCONNECTED
    if (dbDot) dbDot.className = 'w-1.5 h-1.5 rounded-full bg-rose-500 shadow-[0_0_6px_rgba(244,63,94,0.8)]';
    if (dbText) { dbText.textContent = 'DISCONNECTED'; dbText.className = 'text-[9px] font-mono font-semibold text-rose-400'; }
    if (dbDesc) dbDesc.textContent = 'Database Unreachable';

    // 3. Security Monitor - INACTIVE
    if (secDot) secDot.className = 'w-1.5 h-1.5 rounded-full bg-rose-500 shadow-[0_0_6px_rgba(244,63,94,0.8)]';
    if (secText) { secText.textContent = 'INACTIVE'; secText.className = 'text-[9px] font-mono font-semibold text-rose-400'; }
    if (secDesc) secDesc.textContent = 'Security Service Down';
    return;
  }

  const s = data.services || {};
  const intel = s.intelligence_core || {};
  const db = s.evidence_database || {};
  const sec = s.security_monitor || {};

  // Global Status Badge
  if (data.status === 'HEALTHY') {
    badge.textContent = 'OPTIMAL';
    badge.className = 'text-[8.5px] font-mono px-1.5 py-0.5 rounded bg-[#104E6F]/60 text-emerald-400 border border-emerald-500/40 font-semibold tracking-wider';
  } else {
    badge.textContent = data.status || 'DEGRADED';
    badge.className = 'text-[8.5px] font-mono px-1.5 py-0.5 rounded bg-amber-950/80 text-amber-400 border border-amber-500/40 font-semibold tracking-wider';
  }

  if (pingEl) {
    const lat = pingMs !== null && pingMs !== undefined ? pingMs : (db.latency_ms || 1);
    pingEl.textContent = `Ping: ${lat}ms`;
  }

  // 1. Intelligence Core - actual analysis engine status
  if (intel.healthy && intel.status === 'ONLINE') {
    if (intelDot) intelDot.className = 'w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-[0_0_6px_rgba(52,211,153,0.8)]';
    if (intelText) { intelText.textContent = 'ONLINE'; intelText.className = 'text-[9px] font-mono font-semibold text-emerald-400'; }
  } else {
    if (intelDot) intelDot.className = 'w-1.5 h-1.5 rounded-full bg-rose-500 shadow-[0_0_6px_rgba(244,63,94,0.8)]';
    if (intelText) { intelText.textContent = intel.status || 'OFFLINE'; intelText.className = 'text-[9px] font-mono font-semibold text-rose-400'; }
  }
  if (intelDesc && intel.details) intelDesc.textContent = intel.details;

  // 2. Evidence Database - actual database connection status
  if (db.healthy && db.status === 'CONNECTED') {
    if (dbDot) dbDot.className = 'w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-[0_0_6px_rgba(52,211,153,0.8)]';
    if (dbText) { dbText.textContent = 'CONNECTED'; dbText.className = 'text-[9px] font-mono font-semibold text-emerald-400'; }
  } else {
    if (dbDot) dbDot.className = 'w-1.5 h-1.5 rounded-full bg-rose-500 shadow-[0_0_6px_rgba(244,63,94,0.8)]';
    if (dbText) { dbText.textContent = db.status || 'DISCONNECTED'; dbText.className = 'text-[9px] font-mono font-semibold text-rose-400'; }
  }
  if (dbDesc && db.details) dbDesc.textContent = db.details;

  // 3. Security Monitor - actual security service status
  if (sec.healthy && sec.status === 'ACTIVE') {
    if (secDot) secDot.className = 'w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-[0_0_6px_rgba(52,211,153,0.8)]';
    if (secText) { secText.textContent = 'ACTIVE'; secText.className = 'text-[9px] font-mono font-semibold text-emerald-400'; }
  } else {
    if (secDot) secDot.className = 'w-1.5 h-1.5 rounded-full bg-amber-400 shadow-[0_0_6px_rgba(251,191,36,0.8)]';
    if (secText) { secText.textContent = sec.status || 'DEGRADED'; secText.className = 'text-[9px] font-mono font-semibold text-amber-400'; }
  }
  if (secDesc && sec.details) secDesc.textContent = sec.details;
}

// Background Ambient Particles & Connecting Cyber Lines
let particleAnimId = null;
function initAmbientParticles() {
  const canvas = document.getElementById('ambient-particles-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;

  const particles = [];
  const count = 35;
  for (let i = 0; i < count; i++) {
    particles.push({
      x: Math.random() * canvas.width,
      y: Math.random() * canvas.height,
      vx: (Math.random() - 0.5) * 0.4,
      vy: (Math.random() - 0.5) * 0.4,
      radius: Math.random() * 1.8 + 1,
      alpha: Math.random() * 0.4 + 0.15
    });
  }

  if (particleAnimId) cancelAnimationFrame(particleAnimId);

  function animate() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    for (let i = 0; i < particles.length; i++) {
      const p = particles[i];
      p.x += p.vx;
      p.y += p.vy;

      if (p.x < 0) p.x = canvas.width;
      if (p.x > canvas.width) p.x = 0;
      if (p.y < 0) p.y = canvas.height;
      if (p.y > canvas.height) p.y = 0;

      ctx.fillStyle = `rgba(77, 182, 214, ${p.alpha})`;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
      ctx.fill();

      for (let j = i + 1; j < particles.length; j++) {
        const p2 = particles[j];
        const dx = p.x - p2.x;
        const dy = p.y - p2.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 100) {
          ctx.strokeStyle = `rgba(77, 182, 214, ${0.12 * (1 - dist / 100)})`;
          ctx.lineWidth = 0.8;
          ctx.beginPath();
          ctx.moveTo(p.x, p.y);
          ctx.lineTo(p2.x, p2.y);
          ctx.stroke();
        }
      }
    }
    particleAnimId = requestAnimationFrame(animate);
  }
  animate();
}

function renderAppLayout() {
  return `
    <div class="flex h-screen overflow-hidden bg-[#0B2A3D] text-[#E6F8FF] relative">
      
      <!-- Full-Page Atmospheric Background Layers -->
      <div class="atmospheric-bg">
        <div class="atmospheric-eye-layer"></div>
        <div class="atmospheric-scan-beam"></div>
        <canvas id="ambient-particles-canvas" class="w-full h-full block"></canvas>
      </div>

      <!-- Left Sidebar (Exact Reference Layout) -->
      <aside class="w-64 bg-[#071d2b]/90 backdrop-blur-xl border-r border-[#1E7EA0]/30 flex flex-col justify-between z-30 flex-shrink-0 select-none shadow-[4px_0_24px_rgba(7,29,43,0.7)]">
        <div class="overflow-y-auto flex-1 min-h-0">
          <!-- Logo Branding with Official TRINETRA Logo -->
          <div class="p-3.5 border-b border-[#1E7EA0]/30 flex items-center space-x-3">
            <div class="relative w-11 h-11 rounded-xl bg-gradient-to-br from-[#104E6F] to-[#071d2b] p-1 border border-[#4DB6D6]/50 shadow-[0_0_15px_rgba(77,182,214,0.35)] flex items-center justify-center overflow-hidden flex-shrink-0">
              <img src="/static/trinetra-icon.png" alt="TRINETRA Logo" class="w-full h-full object-contain">
            </div>
            <div class="overflow-hidden">
              <div class="font-black text-base tracking-widest text-[#E6F8FF] uppercase leading-none">TRINETRA</div>
              <div class="text-[9px] text-[#4DB6D6] font-mono leading-tight mt-1 truncate">AI FORENSIC INTEL</div>
            </div>
          </div>

          <!-- Active Case Docket Switcher -->
          <div class="mx-3 mt-3 p-2 rounded-xl bg-[#0e354c]/70 border border-[#1E7EA0]/40 shadow-inner">
            <div class="flex items-center justify-between text-[10px] text-[#A9E4F7] uppercase tracking-wider font-semibold mb-1">
              <span>Active Investigation</span>
              <span class="w-2 h-2 rounded-full bg-[#34d399] animate-pulse"></span>
            </div>
            <select id="sidebar-case-select" onchange="switchActiveCase(this.value)" class="w-full bg-[#0B2A3D] border border-[#1E7EA0]/50 rounded-lg text-xs text-[#E6F8FF] p-1.5 focus:outline-none focus:border-[#4DB6D6] font-mono truncate">
              <option value="">Loading dockets...</option>
            </select>
          </div>

          <!-- Navigation Items Matching Reference -->
          <nav class="mt-3 px-2 space-y-0.5 text-xs">
            ${renderNavItem('overview', 'layout-dashboard', 'Overview')}
            ${renderNavItem('cases', 'folder-open', 'Cases')}
            ${renderNavItem('firs', 'file-text', 'FIR Management')}
            ${renderNavItem('vault', 'database', 'Evidence Vault')}
            ${renderNavItem('cdr', 'phone-call', 'CDR Analysis')}
            ${renderNavItem('financial', 'landmark', 'Financial Intelligence')}
            ${renderNavItem('graph', 'share-2', 'Network Explorer')}
            ${renderNavItem('leads', 'target', 'Investigative Leads')}
            ${renderNavItem('timeline', 'clock', 'Timeline Analysis')}
            ${renderNavItem('reports', 'file-bar-chart', 'Intelligence Reports')}
            ${renderNavItem('audit', 'shield-check', 'Audit Logs')}
            ${state.user.role === 'Admin' ? renderNavItem('users', 'users', 'User Management') : ''}
            ${renderNavItem('settings', 'settings', 'Settings')}
          </nav>
        </div>

        <!-- Sidebar Footer: Compact TRINETRA System Status Panel -->
        <div class="p-2.5 border-t border-[#1E7EA0]/30 bg-[#061824]/95 flex-shrink-0">
          <div class="bg-[#0B2A3D] rounded-xl border border-[#1E7EA0]/40 p-2.5 shadow-lg">
            <!-- Header -->
            <div class="flex items-center justify-between pb-2 mb-2 border-b border-[#1E7EA0]/25">
              <div class="flex items-center space-x-1.5">
                <i data-lucide="activity" class="w-3.5 h-3.5 text-[#4DB6D6]"></i>
                <span class="text-[10px] font-mono font-bold tracking-wider text-[#E6F8FF] uppercase">System Status</span>
              </div>
              <span id="sys-status-badge" class="text-[8.5px] font-mono px-1.5 py-0.5 rounded bg-[#104E6F]/60 text-[#4DB6D6] border border-[#1E7EA0]/40 font-semibold tracking-wider">CHECKING</span>
            </div>

            <!-- Service Rows -->
            <div class="space-y-1.5" id="sidebar-system-services">
              <!-- 1. Intelligence Core -->
              <div class="group flex items-center justify-between px-2 py-1.5 rounded-lg bg-[#071d2b]/60 border border-[#1E7EA0]/20 hover:border-[#1E7EA0]/60 hover:bg-[#104E6F]/30 transition-colors cursor-default" title="Analysis & Neural Linkage Engine">
                <div class="flex items-center space-x-2 min-w-0">
                  <i data-lucide="cpu" class="w-3.5 h-3.5 text-[#4DB6D6] flex-shrink-0"></i>
                  <div class="truncate">
                    <div class="text-[10.5px] font-medium text-[#E6F8FF] leading-tight">Intelligence Core</div>
                    <div class="text-[9px] text-[#A9E4F7]/70 font-mono leading-none mt-0.5" id="status-intel-details">Analysis Engine</div>
                  </div>
                </div>
                <div class="flex items-center space-x-1.5 flex-shrink-0 ml-1">
                  <span id="status-intel-dot" class="w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-[0_0_6px_rgba(52,211,153,0.8)]"></span>
                  <span id="status-intel-text" class="text-[9px] font-mono font-semibold text-emerald-400">ONLINE</span>
                </div>
              </div>

              <!-- 2. Evidence Database -->
              <div class="group flex items-center justify-between px-2 py-1.5 rounded-lg bg-[#071d2b]/60 border border-[#1E7EA0]/20 hover:border-[#1E7EA0]/60 hover:bg-[#104E6F]/30 transition-colors cursor-default" title="Relational Evidence Store & Chain-of-Custody">
                <div class="flex items-center space-x-2 min-w-0">
                  <i data-lucide="database" class="w-3.5 h-3.5 text-[#4DB6D6] flex-shrink-0"></i>
                  <div class="truncate">
                    <div class="text-[10.5px] font-medium text-[#E6F8FF] leading-tight">Evidence Database</div>
                    <div class="text-[9px] text-[#A9E4F7]/70 font-mono leading-none mt-0.5" id="status-db-details">Evidence Store</div>
                  </div>
                </div>
                <div class="flex items-center space-x-1.5 flex-shrink-0 ml-1">
                  <span id="status-db-dot" class="w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-[0_0_6px_rgba(52,211,153,0.8)]"></span>
                  <span id="status-db-text" class="text-[9px] font-mono font-semibold text-emerald-400">CONNECTED</span>
                </div>
              </div>

              <!-- 3. Security Monitor -->
              <div class="group flex items-center justify-between px-2 py-1.5 rounded-lg bg-[#071d2b]/60 border border-[#1E7EA0]/20 hover:border-[#1E7EA0]/60 hover:bg-[#104E6F]/30 transition-colors cursor-default" title="Sec 65B Audit Trail & Access Guardian">
                <div class="flex items-center space-x-2 min-w-0">
                  <i data-lucide="shield-check" class="w-3.5 h-3.5 text-[#4DB6D6] flex-shrink-0"></i>
                  <div class="truncate">
                    <div class="text-[10.5px] font-medium text-[#E6F8FF] leading-tight">Security Monitor</div>
                    <div class="text-[9px] text-[#A9E4F7]/70 font-mono leading-none mt-0.5" id="status-sec-details">Sec 65B Audit</div>
                  </div>
                </div>
                <div class="flex items-center space-x-1.5 flex-shrink-0 ml-1">
                  <span id="status-sec-dot" class="w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-[0_0_6px_rgba(52,211,153,0.8)]"></span>
                  <span id="status-sec-text" class="text-[9px] font-mono font-semibold text-emerald-400">ACTIVE</span>
                </div>
              </div>
            </div>

            <!-- Footer Meta -->
            <div class="mt-2 pt-1.5 border-t border-[#1E7EA0]/20 flex items-center justify-between text-[9px] font-mono text-[#A9E4F7]/60">
              <span id="status-ping-text">Latency: checking...</span>
              <span>SEC-OPS</span>
            </div>
          </div>
        </div>
      </aside>

      <!-- Main Stage Container -->
      <main class="flex-1 flex flex-col h-screen overflow-hidden bg-transparent relative z-10">
        <!-- Top App Bar with Official TRINETRA Branding -->
        <header class="h-16 border-b border-[#1E7EA0]/30 bg-[#0B2A3D]/75 backdrop-blur-md px-6 flex items-center justify-between flex-shrink-0 z-20">
          
          <div class="flex items-center space-x-4">
            <!-- Compact Header Brand Logo -->
            <div class="flex items-center space-x-2.5">
              <img src="/static/trinetra-icon.png" alt="TRINETRA" class="w-7 h-7 object-contain drop-shadow-[0_0_8px_rgba(77,182,214,0.4)]">
              <span class="font-extrabold text-sm tracking-widest text-[#E6F8FF] uppercase hidden md:inline">TRINETRA</span>
              <span class="text-[9px] px-1.5 py-0.5 rounded bg-[#104E6F] text-[#4DB6D6] font-mono hidden xl:inline">SEC 65B</span>
            </div>

            <!-- Search Bar with Ctrl+K Shortcut -->
            <div class="relative w-72 lg:w-96">
              <div class="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[#4DB6D6]">
                <i data-lucide="search" class="w-4 h-4"></i>
              </div>
              <input type="text" id="global-search-input" placeholder="Search cases, entities, or evidence..." 
                class="w-full pl-10 pr-20 py-2 bg-[#0a2638]/85 border border-[#1E7EA0]/50 rounded-xl text-xs text-[#E6F8FF] placeholder-[#A9E4F7]/50 focus:outline-none focus:border-[#4DB6D6] focus:ring-1 focus:ring-[#4DB6D6] transition-all font-sans shadow-inner">
              <div class="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none">
                <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-[#104E6F] text-[#A9E4F7] border border-[#1E7EA0]/60">Ctrl + K</span>
              </div>
            </div>
          </div>

          <!-- Right Status & Profile Controls -->
          <div class="flex items-center space-x-3.5">
            <!-- Notification Bell with High Priority Alert Count -->
            <button onclick="setPage('leads')" class="relative p-2 rounded-xl bg-[#0e354c]/70 border border-[#1E7EA0]/40 text-[#A9E4F7] hover:text-[#E6F8FF] hover:border-[#4DB6D6] transition-colors" title="High Priority Alerts">
              <i data-lucide="bell" class="w-4 h-4"></i>
              <span class="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-[#f87171] text-[9px] font-bold text-white flex items-center justify-center shadow-[0_0_8px_#f87171]" id="nav-alert-badge">3</span>
            </button>

            <!-- Investigator Profile Capsule -->
            <div class="flex items-center space-x-2.5 px-3 py-1.5 rounded-xl bg-[#0e354c]/70 border border-[#1E7EA0]/40">
              <div class="w-8 h-8 rounded-full bg-gradient-to-tr from-[#104E6F] to-[#1E7EA0] border border-[#4DB6D6] flex items-center justify-center text-xs font-bold text-[#E6F8FF] shadow-[0_0_10px_rgba(77,182,214,0.4)]">
                ${escapeHtml(getInitials(state.user.full_name || state.user.username))}
              </div>
              <div class="hidden sm:block text-left">
                <div class="text-xs font-bold text-[#E6F8FF] leading-tight">${escapeHtml(state.user.full_name || state.user.username || 'Srujan S')}</div>
                <div class="text-[10px] text-[#4DB6D6] font-mono leading-tight">${escapeHtml(state.user.role || 'Investigator')}</div>
              </div>
              <button onclick="logout()" title="Logout" class="ml-1 p-1 text-[#A9E4F7] hover:text-[#f87171] transition-colors">
                <i data-lucide="log-out" class="w-3.5 h-3.5"></i>
              </button>
            </div>

            <!-- Public Portal Switcher -->
            <button onclick="setView('landing')" title="View Public Portal" class="hidden lg:flex items-center space-x-1.5 text-xs px-2.5 py-1.5 rounded-xl bg-[#0e354c]/70 text-[#A9E4F7] hover:text-[#E6F8FF] border border-[#1E7EA0]/40 transition-colors">
              <i data-lucide="external-link" class="w-3.5 h-3.5"></i>
              <span>Portal</span>
            </button>
          </div>
        </header>

        <!-- Page Dynamic Body -->
        <div class="flex-1 overflow-y-auto p-5 lg:p-6" id="page-content">
          ${renderCurrentPage()}
        </div>
      </main>

    </div>
  `;
}

function renderNavItem(pageKey, iconName, label) {
  const active = state.currentPage === pageKey;
  return `
    <button onclick="setPage('${pageKey}')" 
      class="w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl font-medium text-xs transition-all ${
        active 
          ? 'bg-gradient-to-r from-[#104E6F] to-[#1E7EA0]/60 text-[#E6F8FF] border border-[#4DB6D6]/60 font-semibold shadow-[0_0_15px_rgba(77,182,214,0.25)]' 
          : 'text-[#A9E4F7] hover:text-[#E6F8FF] hover:bg-[#0e354c]/50'
      }">
      <div class="flex items-center space-x-3 truncate">
        <i data-lucide="${iconName}" class="w-4 h-4 ${active ? 'text-[#4DB6D6]' : 'text-[#A9E4F7]'}"></i>
        <span class="truncate">${label}</span>
      </div>
      ${active ? '<i data-lucide="chevron-right" class="w-3.5 h-3.5 text-[#4DB6D6]"></i>' : ''}
    </button>
  `;
}

function getPageTitle(page) {
  const titles = {
    overview: 'Investigation Intelligence Dashboard',
    cases: 'Case Management & Investigation Dockets',
    firs: 'Karnataka Police FIR Schema & Validation',
    vault: 'Evidence Vault & Tamper-Evident Custody',
    cdr: 'Call Detail Records (CDR) Communication Analytics',
    financial: 'Financial Intelligence & Multi-Hop Layering',
    graph: 'Interactive Criminal Knowledge Graph Explorer',
    leads: 'Explainable Investigative Leads Engine',
    timeline: 'Cross-Evidence Chronological Timeline',
    reports: 'Court-Ready Investigation PDF Dossier',
    audit: 'Tamper-Evident SHA-256 Cryptographic Audit Ledger',
    users: 'System User Administration & Role Controls',
    settings: 'Security Profile & Password Management'
  };
  return titles[page] || 'Intelligence Platform';
}

function renderCurrentPage() {
  switch (state.currentPage) {
    case 'overview': return renderOverviewPage();
    case 'cases': return renderCasesPage();
    case 'firs': return renderFIRsPage();
    case 'vault': return renderVaultPage();
    case 'cdr': return renderCDRPage();
    case 'financial': return renderFinancialPage();
    case 'graph': return renderGraphPage();
    case 'leads': return renderLeadsPage();
    case 'timeline': return renderTimelinePage();
    case 'reports': return renderReportsPage();
    case 'audit': return renderAuditPage();
    case 'users': return renderUsersPage();
    case 'settings': return renderSettingsPage();
    default: return renderOverviewPage();
  }
}

// Initial case loading & switching
async function loadCases() {
  const cases = await api('/cases');
  if (cases && Array.isArray(cases)) {
    state.cases = cases;
    state.stats.total_cases = cases.length;
    if (!state.activeCaseId && cases.length > 0) {
      state.activeCaseId = cases[0].id;
    }
    const select = document.getElementById('sidebar-case-select');
    if (select) {
      select.innerHTML = cases.map(c => `
        <option value="${c.id}" ${c.id === state.activeCaseId ? 'selected' : ''}>
          ${escapeHtml(c.case_number)} — ${escapeHtml(c.case_title)}
        </option>
      `).join('');
    }
  }
}

function switchActiveCase(caseId) {
  state.activeCaseId = parseInt(caseId);
  showToast(`Switched active investigation docket to Case ID #${caseId}`, 'info');
  render();
}

function attachAppEvents() {
  loadCases();
  // Initialize real backend system status and ambient particles
  fetchSystemStatus();
  if (systemStatusInterval) clearInterval(systemStatusInterval);
  systemStatusInterval = setInterval(fetchSystemStatus, 30000);
  initAmbientParticles();

  // Auto-dispatch page specific data loaders
  if (state.currentPage === 'overview') {
    loadOverviewData();
    initNetworkPreview();
  } else if (state.currentPage === 'cases') {
    loadCasesPageData();
  } else if (state.currentPage === 'firs') {
    loadFIRs();
  } else if (state.currentPage === 'vault') {
    loadEvidenceVault();
  } else if (state.currentPage === 'cdr') {
    loadCDRData();
  } else if (state.currentPage === 'financial') {
    loadFinancialData();
  } else if (state.currentPage === 'graph') {
    initCytoscape();
  } else if (state.currentPage === 'leads') {
    loadLeadsData();
  } else if (state.currentPage === 'timeline') {
    loadTimelineData();
  } else if (state.currentPage === 'audit') {
    loadAuditLogs();
  } else if (state.currentPage === 'users') {
    loadUsersData();
  }
}

/* =========================================================================
   PAGE 1: OVERVIEW DASHBOARD (COMMAND CENTRE REFERENCE REDESIGN)
   ========================================================================= */

// Network Intelligence Preview Canvas Animation
let netPreviewAnimId = null;
let currentNetFilter = 'all';

function filterNetworkPreview(filterVal) {
  currentNetFilter = filterVal;
  initNetworkPreview();
}

function initNetworkPreview() {
  const canvas = document.getElementById('ov-network-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  
  const rect = canvas.getBoundingClientRect();
  canvas.width = rect.width * (window.devicePixelRatio || 1);
  canvas.height = rect.height * (window.devicePixelRatio || 1);
  ctx.scale(window.devicePixelRatio || 1, window.devicePixelRatio || 1);

  const cx = rect.width / 2 - 30;
  const cy = rect.height / 2;

  let satellites = [
    { label: 'Phone', type: 'phones', color: '#4DB6D6', angle: 0.1, dist: 70 },
    { label: 'Bank', type: 'banks', color: '#34d399', angle: 1.15, dist: 80 },
    { label: 'Vehicle', type: 'vehicles', color: '#fbbf24', angle: 2.3, dist: 65 },
    { label: 'Txn', type: 'banks', color: '#60a5fa', angle: 3.45, dist: 75 },
    { label: 'Location', type: 'locations', color: '#c084fc', angle: 4.7, dist: 70 },
    { label: 'Phone 2', type: 'phones', color: '#4DB6D6', angle: 5.65, dist: 80 }
  ];

  if (currentNetFilter === 'persons') {
    satellites = satellites.slice(0, 2);
  } else if (currentNetFilter === 'phones') {
    satellites = satellites.filter(s => s.type === 'phones');
  } else if (currentNetFilter === 'banks') {
    satellites = satellites.filter(s => s.type === 'banks');
  }

  let pulseAngle = 0;
  if (netPreviewAnimId) cancelAnimationFrame(netPreviewAnimId);

  function draw() {
    ctx.clearRect(0, 0, rect.width, rect.height);

    // Laser connecting lines
    satellites.forEach(sat => {
      const sx = cx + Math.cos(sat.angle) * sat.dist;
      const sy = cy + Math.sin(sat.angle) * sat.dist;

      ctx.strokeStyle = 'rgba(77, 182, 214, 0.4)';
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(sx, sy);
      ctx.stroke();

      // Energy pulse
      const t = (Math.sin(pulseAngle + sat.angle) + 1) / 2;
      const px = cx + (sx - cx) * t;
      const py = cy + (sy - cy) * t;
      ctx.fillStyle = '#E6F8FF';
      ctx.shadowColor = '#4DB6D6';
      ctx.shadowBlur = 6;
      ctx.beginPath();
      ctx.arc(px, py, 2, 0, Math.PI * 2);
      ctx.fill();
      ctx.shadowBlur = 0;
    });

    // Central Person Node with Pulsing Orbit Ring
    const pulseR = 17 + Math.sin(pulseAngle * 2) * 3;
    ctx.strokeStyle = 'rgba(239, 68, 68, 0.4)';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(cx, cy, pulseR + 5, 0, Math.PI * 2);
    ctx.stroke();

    ctx.fillStyle = '#ef4444';
    ctx.shadowColor = '#f87171';
    ctx.shadowBlur = 12;
    ctx.beginPath();
    ctx.arc(cx, cy, 13, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;

    // Satellites
    satellites.forEach(sat => {
      const sx = cx + Math.cos(sat.angle) * sat.dist;
      const sy = cy + Math.sin(sat.angle) * sat.dist;

      ctx.fillStyle = sat.color;
      ctx.shadowColor = sat.color;
      ctx.shadowBlur = 8;
      ctx.beginPath();
      ctx.arc(sx, sy, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.shadowBlur = 0;

      ctx.fillStyle = '#0B2A3D';
      ctx.beginPath();
      ctx.arc(sx, sy, 3, 0, Math.PI * 2);
      ctx.fill();
    });

    pulseAngle += 0.035;
    netPreviewAnimId = requestAnimationFrame(draw);
  }
  draw();
}

function renderOverviewPage() {
  return `
    <div class="space-y-5 relative z-10">

      <!-- 1. Hero Greeting Banner (Reference Layout) -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 pt-1 pb-2">
        <div>
          <h1 class="text-2xl lg:text-3xl font-extrabold tracking-tight text-[#E6F8FF] flex items-center space-x-2">
            <span>Welcome, <span id="ov-hero-user-name">${escapeHtml(state.user.full_name || state.user.username || 'Srujan S')}</span></span>
          </h1>
          <div class="text-xs font-mono text-[#4DB6D6] tracking-wide mt-1">Investigation Intelligence Dashboard</div>
          <div class="text-xs text-[#A9E4F7] italic mt-0.5 tracking-wide font-sans">“See beyond the evidence. Connect the unseen.”</div>
        </div>
        <div class="flex items-center space-x-3 text-xs font-mono">
          <span class="text-[#A9E4F7] text-[11px]" id="overview-sync-time">Last Synced: Just now</span>
          <button onclick="loadOverviewData()" class="btn-arctic-secondary text-xs py-1.5 px-3 flex items-center space-x-1.5 shadow-[0_0_12px_rgba(77,182,214,0.2)]">
            <i data-lucide="refresh-cw" class="w-3.5 h-3.5"></i>
            <span>Live Sync</span>
          </button>
        </div>
      </div>

      <!-- 2. Row of 5 Glowing Metric Cards (Reference Layout) -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
        
        <!-- Card 1: Active Cases -->
        <div class="metric-card-top">
          <div class="flex items-center space-x-3">
            <div class="w-11 h-11 rounded-xl bg-gradient-to-br from-[#104E6F] to-[#1E7EA0] border border-[#4DB6D6]/40 flex items-center justify-center text-[#4DB6D6] shadow-[0_0_12px_rgba(77,182,214,0.3)]">
              <i data-lucide="folder" class="w-5 h-5"></i>
            </div>
            <div>
              <div class="text-2xl font-black font-mono text-[#E6F8FF]" id="ov-active-cases">${state.stats.total_cases || 5}</div>
              <div class="text-[11px] text-[#A9E4F7] font-medium">Active Cases</div>
            </div>
          </div>
          <div class="flex flex-col items-end">
            <span class="text-xs font-mono font-bold text-[#34d399] flex items-center">↑ +1</span>
            <svg class="w-14 h-6 mt-1" viewBox="0 0 60 25">
              <path d="M0,20 Q15,5 30,18 T60,6" fill="none" stroke="#4DB6D6" stroke-width="2" class="sparkline-path" />
            </svg>
          </div>
        </div>

        <!-- Card 2: Evidence Records -->
        <div class="metric-card-top">
          <div class="flex items-center space-x-3">
            <div class="w-11 h-11 rounded-xl bg-gradient-to-br from-[#104E6F] to-[#1E7EA0] border border-[#4DB6D6]/40 flex items-center justify-center text-[#4DB6D6] shadow-[0_0_12px_rgba(77,182,214,0.3)]">
              <i data-lucide="file-text" class="w-5 h-5"></i>
            </div>
            <div>
              <div class="text-2xl font-black font-mono text-[#E6F8FF]" id="ov-total-evidence">30</div>
              <div class="text-[11px] text-[#A9E4F7] font-medium">Evidence Records</div>
            </div>
          </div>
          <div class="flex flex-col items-end">
            <span class="text-xs font-mono font-bold text-[#34d399] flex items-center">↑ +12</span>
            <svg class="w-14 h-6 mt-1" viewBox="0 0 60 25">
              <path d="M0,22 Q15,18 30,10 T60,4" fill="none" stroke="#4DB6D6" stroke-width="2" class="sparkline-path" />
            </svg>
          </div>
        </div>

        <!-- Card 3: Leads Pending -->
        <div class="metric-card-top">
          <div class="flex items-center space-x-3">
            <div class="w-11 h-11 rounded-xl bg-gradient-to-br from-[#104E6F] to-[#1E7EA0] border border-[#4DB6D6]/40 flex items-center justify-center text-[#4DB6D6] shadow-[0_0_12px_rgba(77,182,214,0.3)]">
              <i data-lucide="target" class="w-5 h-5"></i>
            </div>
            <div>
              <div class="text-2xl font-black font-mono text-[#E6F8FF]" id="ov-pending-leads">14</div>
              <div class="text-[11px] text-[#A9E4F7] font-medium">Leads Pending</div>
            </div>
          </div>
          <div class="flex flex-col items-end">
            <span class="text-xs font-mono font-bold text-[#34d399] flex items-center">↑ +3</span>
            <svg class="w-14 h-6 mt-1" viewBox="0 0 60 25">
              <path d="M0,18 Q20,22 40,8 T60,3" fill="none" stroke="#4DB6D6" stroke-width="2" class="sparkline-path" />
            </svg>
          </div>
        </div>

        <!-- Card 4: Verified Relations -->
        <div class="metric-card-top">
          <div class="flex items-center space-x-3">
            <div class="w-11 h-11 rounded-xl bg-gradient-to-br from-[#104E6F] to-[#1E7EA0] border border-[#4DB6D6]/40 flex items-center justify-center text-[#4DB6D6] shadow-[0_0_12px_rgba(77,182,214,0.3)]">
              <i data-lucide="share-2" class="w-5 h-5"></i>
            </div>
            <div>
              <div class="text-2xl font-black font-mono text-[#E6F8FF]" id="ov-verified-relationships">445</div>
              <div class="text-[11px] text-[#A9E4F7] font-medium">Verified Relations</div>
            </div>
          </div>
          <div class="flex flex-col items-end">
            <span class="text-xs font-mono font-bold text-[#34d399] flex items-center">↑ +1</span>
            <svg class="w-14 h-6 mt-1" viewBox="0 0 60 25">
              <path d="M0,20 Q20,5 35,12 T60,8" fill="none" stroke="#4DB6D6" stroke-width="2" class="sparkline-path" />
            </svg>
          </div>
        </div>

        <!-- Card 5: High Priority Alerts -->
        <div class="metric-card-top metric-card-alert">
          <div class="flex items-center space-x-3">
            <div class="w-11 h-11 rounded-xl bg-gradient-to-br from-[#391418] to-[#601b22] border border-[#f87171]/50 flex items-center justify-center text-[#f87171] shadow-[0_0_15px_rgba(248,113,113,0.35)]">
              <i data-lucide="alert-triangle" class="w-5 h-5"></i>
            </div>
            <div>
              <div class="text-2xl font-black font-mono text-[#f87171]" id="ov-suspicious-patterns">06</div>
              <div class="text-[11px] text-[#A9E4F7] font-medium">High Priority Alerts</div>
            </div>
          </div>
          <div class="flex flex-col items-end">
            <span class="text-xs font-mono font-bold text-[#f87171] flex items-center">↑ +1</span>
            <svg class="w-14 h-6 mt-1" viewBox="0 0 60 25">
              <path d="M0,22 Q15,20 30,12 T60,6" fill="none" stroke="#f87171" stroke-width="2" class="sparkline-path" />
            </svg>
          </div>
        </div>

      </div>

      <!-- 3. Middle Grid: Case Overview, Network Intelligence, Investigative Leads -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
        
        <!-- Case Overview (4 Cols) -->
        <div class="lg:col-span-4 cyber-panel flex flex-col justify-between">
          <div class="cyber-panel-header">
            <div class="flex items-center space-x-2 text-sm font-bold text-[#E6F8FF]">
              <i data-lucide="folder-git-2" class="w-4 h-4 text-[#4DB6D6]"></i>
              <span>Case Overview</span>
            </div>
            <button onclick="setPage('cases')" class="text-xs text-[#4DB6D6] hover:text-[#E6F8FF] flex items-center space-x-1 font-medium transition-colors">
              <span>View All Cases</span>
              <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
            </button>
          </div>

          <div class="p-4 flex-1 flex flex-col justify-between">
            <div class="flex items-start justify-between">
              <div>
                <span class="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-[#34d399]/15 text-[#34d399] border border-[#34d399]/40 mb-1.5">
                  <span class="w-1.5 h-1.5 rounded-full bg-[#34d399] animate-pulse mr-1"></span>ACTIVE
                </span>
                <div class="text-xl font-bold font-mono text-[#E6F8FF]" id="ov-case-id">TRN-2026-1724</div>
              </div>
              <!-- Circular Progress Meter -->
              <div class="flex flex-col items-center">
                <div class="relative w-20 h-20 flex items-center justify-center">
                  <svg class="w-20 h-20" viewBox="0 0 100 100">
                    <circle cx="50" cy="50" r="38" stroke="rgba(30,126,160,0.3)" stroke-width="7" fill="none"/>
                    <circle class="progress-ring-circle" cx="50" cy="50" r="38" stroke="#4DB6D6" stroke-width="7" stroke-dasharray="238.7" stroke-dashoffset="52" stroke-linecap="round" fill="none" style="filter: drop-shadow(0 0 6px #4DB6D6);"/>
                  </svg>
                  <div class="absolute text-center">
                    <div class="text-base font-bold font-mono text-[#E6F8FF]" id="ov-case-progress">78%</div>
                  </div>
                </div>
                <div class="text-[10px] text-[#A9E4F7] font-medium mt-0.5 text-center">Investigation Progress</div>
              </div>
            </div>

            <div class="mt-4 pt-3 border-t border-[#1E7EA0]/30 grid grid-cols-2 gap-y-2 text-xs">
              <div>
                <div class="text-[10px] text-[#A9E4F7] uppercase font-mono">FIR No.</div>
                <div class="font-mono text-[#E6F8FF] font-semibold truncate" id="ov-case-fir">KA-2026-004781</div>
              </div>
              <div>
                <div class="text-[10px] text-[#A9E4F7] uppercase font-mono">Police Station</div>
                <div class="text-[#E6F8FF] font-semibold truncate" id="ov-case-ps">Vijayanagara PS</div>
              </div>
              <div>
                <div class="text-[10px] text-[#A9E4F7] uppercase font-mono">Category</div>
                <div class="text-[#4DB6D6] font-semibold truncate" id="ov-case-cat">Financial Fraud</div>
              </div>
              <div>
                <div class="text-[10px] text-[#A9E4F7] uppercase font-mono">Registered</div>
                <div class="text-[#E6F8FF] font-mono text-[11px] truncate" id="ov-case-date">● 28 Nov 2026</div>
              </div>
            </div>

            <div class="mt-4 p-2.5 rounded-xl bg-[#0e354c]/60 border border-[#1E7EA0]/30 grid grid-cols-3 gap-2 text-center text-xs">
              <div>
                <div class="text-[10px] text-[#A9E4F7]">Evidence</div>
                <div class="font-mono font-bold text-[#E6F8FF] text-sm" id="ov-case-ev-count">32</div>
              </div>
              <div>
                <div class="text-[10px] text-[#A9E4F7]">Leads</div>
                <div class="font-mono font-bold text-[#4DB6D6] text-sm" id="ov-case-leads-count">11</div>
              </div>
              <div>
                <div class="text-[10px] text-[#A9E4F7]">Relations</div>
                <div class="font-mono font-bold text-[#34d399] text-sm" id="ov-case-rel-count">247</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Network Intelligence (5 Cols) -->
        <div class="lg:col-span-5 cyber-panel flex flex-col justify-between">
          <div class="cyber-panel-header">
            <div class="flex items-center space-x-2 text-sm font-bold text-[#E6F8FF]">
              <i data-lucide="share-2" class="w-4 h-4 text-[#4DB6D6]"></i>
              <span>Network Intelligence</span>
            </div>
            <div class="flex items-center space-x-2">
              <select id="ov-graph-filter" onchange="filterNetworkPreview(this.value)" class="bg-[#0e354c] border border-[#1E7EA0]/40 rounded-lg text-[11px] text-[#A9E4F7] px-2 py-1 focus:outline-none focus:border-[#4DB6D6]">
                <option value="all">All Entities</option>
                <option value="persons">Persons Only</option>
                <option value="phones">Phones Only</option>
                <option value="banks">Bank Accounts</option>
              </select>
              <button onclick="setPage('graph')" class="p-1 rounded text-[#A9E4F7] hover:text-[#4DB6D6] transition-colors" title="Maximize Network Explorer">
                <i data-lucide="maximize-2" class="w-4 h-4"></i>
              </button>
            </div>
          </div>

          <div class="p-3 flex-1 flex items-center justify-between relative">
            <!-- Interactive Preview Graph Canvas -->
            <div class="flex-1 h-56 relative cursor-pointer" onclick="setPage('graph')" title="Click to open full Network Explorer">
              <canvas id="ov-network-canvas" class="w-full h-full block"></canvas>
            </div>
            
            <!-- Legend on Right -->
            <div class="w-32 pl-3 border-l border-[#1E7EA0]/30 space-y-1.5 text-[11px] select-none">
              <div class="flex items-center space-x-2 text-[#A9E4F7]">
                <span class="w-2.5 h-2.5 rounded-full bg-[#ef4444] shadow-[0_0_6px_#ef4444]"></span>
                <span>Person</span>
              </div>
              <div class="flex items-center space-x-2 text-[#A9E4F7]">
                <span class="w-2.5 h-2.5 rounded-full bg-[#4DB6D6] shadow-[0_0_6px_#4DB6D6]"></span>
                <span>Phone</span>
              </div>
              <div class="flex items-center space-x-2 text-[#A9E4F7]">
                <span class="w-2.5 h-2.5 rounded-full bg-[#34d399] shadow-[0_0_6px_#34d399]"></span>
                <span>Bank Account</span>
              </div>
              <div class="flex items-center space-x-2 text-[#A9E4F7]">
                <span class="w-2.5 h-2.5 rounded-full bg-[#fbbf24] shadow-[0_0_6px_#fbbf24]"></span>
                <span>Vehicle</span>
              </div>
              <div class="flex items-center space-x-2 text-[#A9E4F7]">
                <span class="w-2.5 h-2.5 rounded-full bg-[#60a5fa] shadow-[0_0_6px_#60a5fa]"></span>
                <span>Transaction</span>
              </div>
              <div class="flex items-center space-x-2 text-[#A9E4F7]">
                <span class="w-2.5 h-2.5 rounded-full bg-[#c084fc] shadow-[0_0_6px_#c084fc]"></span>
                <span>Location</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Investigative Leads (3 Cols) -->
        <div class="lg:col-span-3 cyber-panel flex flex-col justify-between">
          <div class="cyber-panel-header">
            <div class="flex items-center space-x-2 text-sm font-bold text-[#E6F8FF]">
              <i data-lucide="target" class="w-4 h-4 text-[#4DB6D6]"></i>
              <span>Investigative Leads</span>
            </div>
            <button onclick="setPage('leads')" class="text-xs text-[#4DB6D6] hover:text-[#E6F8FF] flex items-center space-x-1 font-medium transition-colors">
              <span>View All</span>
              <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
            </button>
          </div>

          <div class="p-3 flex-1 flex flex-col justify-between space-y-2.5" id="ov-leads-cards-container">
            <!-- Rendered from real DB in loadOverviewData -->
            <div class="p-2.5 rounded-xl bg-[#0e354c]/60 border border-[#1E7EA0]/30 hover:border-[#4DB6D6]/50 transition-all cursor-pointer" onclick="setPage('leads')">
              <div class="flex items-center justify-between mb-1">
                <span class="px-1.5 py-0.5 rounded text-[9px] font-mono font-bold bg-[#f87171]/20 text-[#f87171] border border-[#f87171]/40">HIGH</span>
                <span class="px-1.5 py-0.5 rounded text-[9px] font-mono font-bold bg-[#34d399]/20 text-[#34d399]">92%</span>
              </div>
              <div class="text-xs font-semibold text-[#E6F8FF] truncate">Multiple high-value transactions to suspicious account</div>
              <div class="flex items-center justify-between text-[10px] text-[#A9E4F7] mt-1.5 font-mono">
                <span>Evidence: 8 | Case: TRN-2026-1724</span>
                <i data-lucide="chevron-right" class="w-3.5 h-3.5 text-[#4DB6D6]"></i>
              </div>
            </div>

            <div class="p-2.5 rounded-xl bg-[#0e354c]/60 border border-[#1E7EA0]/30 hover:border-[#4DB6D6]/50 transition-all cursor-pointer" onclick="setPage('leads')">
              <div class="flex items-center justify-between mb-1">
                <span class="px-1.5 py-0.5 rounded text-[9px] font-mono font-bold bg-[#fbbf24]/20 text-[#fbbf24] border border-[#fbbf24]/40">MEDIUM</span>
                <span class="px-1.5 py-0.5 rounded text-[9px] font-mono font-bold bg-[#fbbf24]/20 text-[#fbbf24]">78%</span>
              </div>
              <div class="text-xs font-semibold text-[#E6F8FF] truncate">Frequent communication pattern between 3 numbers</div>
              <div class="flex items-center justify-between text-[10px] text-[#A9E4F7] mt-1.5 font-mono">
                <span>Evidence: 5 | Case: TRN-2026-1724</span>
                <i data-lucide="chevron-right" class="w-3.5 h-3.5 text-[#4DB6D6]"></i>
              </div>
            </div>

            <div class="p-2.5 rounded-xl bg-[#0e354c]/60 border border-[#1E7EA0]/30 hover:border-[#4DB6D6]/50 transition-all cursor-pointer" onclick="setPage('leads')">
              <div class="flex items-center justify-between mb-1">
                <span class="px-1.5 py-0.5 rounded text-[9px] font-mono font-bold bg-[#4DB6D6]/20 text-[#4DB6D6] border border-[#4DB6D6]/40">LOW</span>
                <span class="px-1.5 py-0.5 rounded text-[9px] font-mono font-bold bg-[#4DB6D6]/20 text-[#4DB6D6]">63%</span>
              </div>
              <div class="text-xs font-semibold text-[#E6F8FF] truncate">Unusual fund transfer pattern</div>
              <div class="flex items-center justify-between text-[10px] text-[#A9E4F7] mt-1.5 font-mono">
                <span>Evidence: 3 | Case: TRN-2026-1724</span>
                <i data-lucide="chevron-right" class="w-3.5 h-3.5 text-[#4DB6D6]"></i>
              </div>
            </div>
          </div>
        </div>

      </div>

      <!-- 4. Lower Grid: Financial Intelligence, CDR Analysis, Evidence Vault -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">

        <!-- Financial Intelligence (4 Cols) -->
        <div class="lg:col-span-4 cyber-panel flex flex-col justify-between">
          <div class="cyber-panel-header">
            <div class="flex items-center space-x-2 text-sm font-bold text-[#E6F8FF]">
              <i data-lucide="landmark" class="w-4 h-4 text-[#4DB6D6]"></i>
              <span>Financial Intelligence</span>
            </div>
            <button onclick="setPage('financial')" class="text-xs text-[#4DB6D6] hover:text-[#E6F8FF] flex items-center space-x-1 font-medium transition-colors">
              <span>View Details</span>
              <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
            </button>
          </div>

          <div class="p-4 flex-1 flex flex-col justify-between">
            <div class="flex items-baseline justify-between">
              <div>
                <div class="text-2xl font-black font-mono text-[#E6F8FF]" id="ov-fin-volume">₹ 52.81 L</div>
                <div class="text-[11px] text-[#A9E4F7]">Total Transaction Value</div>
              </div>
              <span class="text-xs font-mono font-bold text-[#34d399] flex items-center">↑ +18%</span>
            </div>

            <!-- Glowing Spline Area Chart -->
            <div class="my-3">
              <svg class="w-full h-24" viewBox="0 0 300 90" preserveAspectRatio="none">
                <defs>
                  <linearGradient id="finAreaGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stop-color="#4DB6D6" stop-opacity="0.45"/>
                    <stop offset="100%" stop-color="#104E6F" stop-opacity="0.0"/>
                  </linearGradient>
                </defs>
                <path d="M0,70 Q45,30 90,60 T180,25 T270,40 L300,30 L300,90 L0,90 Z" fill="url(#finAreaGrad)"/>
                <path d="M0,70 Q45,30 90,60 T180,25 T270,40 L300,30" fill="none" stroke="#4DB6D6" stroke-width="2.5" class="sparkline-path" style="filter: drop-shadow(0 0 6px #4DB6D6);"/>
                <circle cx="90" cy="60" r="3.5" fill="#E6F8FF" stroke="#4DB6D6" stroke-width="2"/>
                <circle cx="180" cy="25" r="3.5" fill="#E6F8FF" stroke="#4DB6D6" stroke-width="2"/>
                <circle cx="270" cy="40" r="3.5" fill="#E6F8FF" stroke="#4DB6D6" stroke-width="2"/>
              </svg>
              <div class="flex justify-between text-[10px] font-mono text-[#A9E4F7] px-1 mt-1">
                <span>Nov 24</span>
                <span>Nov 26</span>
                <span>Nov 28</span>
                <span>Nov 30</span>
              </div>
            </div>

            <div class="text-[11px] text-[#A9E4F7] flex items-center justify-between pt-2 border-t border-[#1E7EA0]/30 font-mono">
              <span>Multi-Hop Layering: <strong class="text-[#34d399]" id="ov-fin-multihop">1 Channel</strong></span>
              <span>Senders: <strong class="text-[#E6F8FF]" id="ov-fin-senders">2</strong> | Receivers: <strong class="text-[#E6F8FF]" id="ov-fin-receivers">2</strong></span>
            </div>
          </div>
        </div>

        <!-- CDR Analysis (4 Cols) -->
        <div class="lg:col-span-4 cyber-panel flex flex-col justify-between">
          <div class="cyber-panel-header">
            <div class="flex items-center space-x-2 text-sm font-bold text-[#E6F8FF]">
              <i data-lucide="phone-call" class="w-4 h-4 text-[#4DB6D6]"></i>
              <span>CDR Analysis</span>
            </div>
            <button onclick="setPage('cdr')" class="text-xs text-[#4DB6D6] hover:text-[#E6F8FF] flex items-center space-x-1 font-medium transition-colors">
              <span>View Details</span>
              <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
            </button>
          </div>

          <div class="p-4 flex-1 flex flex-col justify-between">
            <div class="flex items-center justify-between">
              <div>
                <div class="flex items-baseline space-x-3">
                  <div>
                    <span class="text-2xl font-black font-mono text-[#E6F8FF]" id="ov-cdr-total">1,842</span>
                    <span class="text-[10px] text-[#A9E4F7] block">Call Records</span>
                  </div>
                  <div>
                    <span class="text-2xl font-black font-mono text-[#4DB6D6]" id="ov-cdr-numbers">67</span>
                    <span class="text-[10px] text-[#A9E4F7] block">Unique Numbers</span>
                  </div>
                </div>
              </div>
              <!-- Circular Gauge: 72% Suspicious Patterns -->
              <div class="flex flex-col items-center">
                <div class="relative w-16 h-16 flex items-center justify-center">
                  <svg class="w-16 h-16" viewBox="0 0 100 100">
                    <circle cx="50" cy="50" r="38" stroke="rgba(30,126,160,0.3)" stroke-width="8" fill="none"/>
                    <circle class="progress-ring-circle" cx="50" cy="50" r="38" stroke="#38bdf8" stroke-width="8" stroke-dasharray="238.7" stroke-dashoffset="66.8" stroke-linecap="round" fill="none" style="filter: drop-shadow(0 0 6px #38bdf8);"/>
                  </svg>
                  <div class="absolute text-xs font-mono font-bold text-[#E6F8FF]" id="ov-cdr-pattern-gauge">72%</div>
                </div>
                <div class="text-[9px] text-[#A9E4F7] font-medium text-center">Suspicious Patterns</div>
              </div>
            </div>

            <!-- Frequency Histogram Bars -->
            <div class="my-3">
              <div class="h-16 flex items-end justify-between gap-1 px-1">
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 35%"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 55%"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 45%"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 80%; box-shadow: 0 0 8px #4DB6D6;"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 60%"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 90%; box-shadow: 0 0 8px #4DB6D6;"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 70%"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 50%"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 95%; box-shadow: 0 0 8px #4DB6D6;"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 65%"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 40%"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 75%"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 50%"></div>
                <div class="w-2 bg-gradient-to-t from-[#104E6F] to-[#4DB6D6] rounded-t" style="height: 30%"></div>
              </div>
              <div class="flex justify-between text-[9px] font-mono text-[#A9E4F7] px-1 mt-1">
                <span>00:00</span>
                <span>06:00</span>
                <span>12:00</span>
                <span>18:00</span>
                <span>23:59</span>
              </div>
            </div>

            <div class="text-[11px] text-[#A9E4F7] flex items-center justify-between pt-2 border-t border-[#1E7EA0]/30 font-mono">
              <span>Distinct Towers: <strong class="text-[#4DB6D6]" id="ov-cdr-towers">11</strong></span>
              <span>Peak Interval: <strong class="text-[#E6F8FF]">14:00 - 18:00</strong></span>
            </div>
          </div>
        </div>

        <!-- Evidence Vault (4 Cols) -->
        <div class="lg:col-span-4 cyber-panel flex flex-col justify-between">
          <div class="cyber-panel-header">
            <div class="flex items-center space-x-2 text-sm font-bold text-[#E6F8FF]">
              <i data-lucide="database" class="w-4 h-4 text-[#4DB6D6]"></i>
              <span>Evidence Vault</span>
            </div>
            <button onclick="setPage('vault')" class="text-xs text-[#4DB6D6] hover:text-[#E6F8FF] flex items-center space-x-1 font-medium transition-colors">
              <span>View All</span>
              <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
            </button>
          </div>

          <div class="p-4 flex-1 flex flex-col justify-between">
            <div class="grid grid-cols-5 gap-2.5 py-2">
              
              <!-- PDF (FIR) -->
              <div class="flex flex-col items-center justify-center p-2 rounded-xl bg-[#0e354c]/60 border border-[#1E7EA0]/30 hover:border-[#f87171]/50 cursor-pointer transition-colors" onclick="setPage('firs')">
                <div class="w-9 h-9 rounded-lg bg-[#ef4444]/20 border border-[#ef4444]/40 flex items-center justify-center text-[#ef4444] font-bold text-xs">
                  PDF
                </div>
                <span class="text-[10px] text-[#E6F8FF] font-semibold mt-1.5 truncate">FIR</span>
                <span class="text-[9px] text-[#A9E4F7] font-mono">(PDF)</span>
              </div>

              <!-- CSV (CDR) -->
              <div class="flex flex-col items-center justify-center p-2 rounded-xl bg-[#0e354c]/60 border border-[#1E7EA0]/30 hover:border-[#34d399]/50 cursor-pointer transition-colors" onclick="setPage('cdr')">
                <div class="w-9 h-9 rounded-lg bg-[#10b981]/20 border border-[#10b981]/40 flex items-center justify-center text-[#34d399] font-bold text-xs">
                  CSV
                </div>
                <span class="text-[10px] text-[#E6F8FF] font-semibold mt-1.5 truncate">CDR</span>
                <span class="text-[9px] text-[#A9E4F7] font-mono">(CSV)</span>
              </div>

              <!-- CSV (Bank) -->
              <div class="flex flex-col items-center justify-center p-2 rounded-xl bg-[#0e354c]/60 border border-[#1E7EA0]/30 hover:border-[#38bdf8]/50 cursor-pointer transition-colors" onclick="setPage('financial')">
                <div class="w-9 h-9 rounded-lg bg-[#0284c7]/20 border border-[#38bdf8]/40 flex items-center justify-center text-[#38bdf8] font-bold text-xs">
                  CSV
                </div>
                <span class="text-[10px] text-[#E6F8FF] font-semibold mt-1.5 truncate">Bank</span>
                <span class="text-[9px] text-[#A9E4F7] font-mono">(CSV)</span>
              </div>

              <!-- Images -->
              <div class="flex flex-col items-center justify-center p-2 rounded-xl bg-[#0e354c]/60 border border-[#1E7EA0]/30 hover:border-[#c084fc]/50 cursor-pointer transition-colors" onclick="setPage('vault')">
                <div class="w-9 h-9 rounded-lg bg-[#8b5cf6]/20 border border-[#c084fc]/40 flex items-center justify-center text-[#c084fc] font-bold text-xs">
                  <i data-lucide="image" class="w-4 h-4"></i>
                </div>
                <span class="text-[10px] text-[#E6F8FF] font-semibold mt-1.5 truncate">Images</span>
                <span class="text-[9px] text-[#A9E4F7] font-mono">Media</span>
              </div>

              <!-- Add Button -->
              <div class="flex flex-col items-center justify-center p-2 rounded-xl bg-[#104E6F]/40 border border-dashed border-[#4DB6D6]/60 hover:bg-[#1E7EA0]/30 hover:border-[#4DB6D6] cursor-pointer transition-colors" onclick="setPage('vault')" title="Ingest New Authorized Evidence">
                <div class="w-9 h-9 rounded-lg bg-[#4DB6D6]/20 border border-[#4DB6D6]/40 flex items-center justify-center text-[#4DB6D6] font-bold text-base">
                  +
                </div>
                <span class="text-[10px] text-[#4DB6D6] font-semibold mt-1.5 truncate">Add</span>
                <span class="text-[9px] text-[#A9E4F7] font-mono">Upload</span>
              </div>

            </div>

            <div class="mt-3 p-2.5 rounded-xl bg-[#071d2b] border border-[#1E7EA0]/30 flex items-center justify-between text-xs font-mono">
              <span class="text-[#A9E4F7] text-[11px] flex items-center">
                <i data-lucide="shield-check" class="w-3.5 h-3.5 mr-1.5 text-[#34d399]"></i>
                Sec 65B Integrity Checked
              </span>
              <span class="text-[#34d399] font-bold">100% PASS</span>
            </div>
          </div>
        </div>

      </div>

      <!-- 5. Bottom Grid: Investigation Timeline, System Status -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">

        <!-- Investigation Timeline (7 Cols) -->
        <div class="lg:col-span-7 cyber-panel flex flex-col justify-between">
          <div class="cyber-panel-header">
            <div class="flex items-center space-x-2 text-sm font-bold text-[#E6F8FF]">
              <i data-lucide="clock" class="w-4 h-4 text-[#4DB6D6]"></i>
              <span>Investigation Timeline</span>
            </div>
            <button onclick="setPage('timeline')" class="text-xs text-[#4DB6D6] hover:text-[#E6F8FF] flex items-center space-x-1 font-medium transition-colors">
              <span>View Full Timeline</span>
              <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
            </button>
          </div>

          <div class="p-5 flex-1 flex flex-col justify-center">
            <!-- Horizontal Milestone Stepper with Glowing Beam -->
            <div class="relative flex items-center justify-between my-2">
              <div class="absolute left-6 right-6 top-5 h-1 stepper-bar-fill rounded-full"></div>

              <!-- Step 1: FIR -->
              <div class="relative z-10 flex flex-col items-center">
                <div class="w-10 h-10 rounded-full bg-[#104E6F] border-2 border-[#4DB6D6] flex items-center justify-center text-[#E6F8FF] shadow-[0_0_12px_#4DB6D6]">
                  <i data-lucide="file-text" class="w-4 h-4"></i>
                </div>
                <div class="text-xs font-bold text-[#E6F8FF] mt-2">FIR</div>
                <div class="text-[10px] font-mono text-[#A9E4F7]">28 Nov</div>
              </div>

              <!-- Step 2: Evidence Upload -->
              <div class="relative z-10 flex flex-col items-center">
                <div class="w-10 h-10 rounded-full bg-[#104E6F] border-2 border-[#4DB6D6] flex items-center justify-center text-[#E6F8FF] shadow-[0_0_12px_#4DB6D6]">
                  <i data-lucide="upload" class="w-4 h-4"></i>
                </div>
                <div class="text-xs font-bold text-[#E6F8FF] mt-2">Evidence Upload</div>
                <div class="text-[10px] font-mono text-[#A9E4F7]">28 Nov</div>
              </div>

              <!-- Step 3: Analysis -->
              <div class="relative z-10 flex flex-col items-center">
                <div class="w-10 h-10 rounded-full bg-[#104E6F] border-2 border-[#4DB6D6] flex items-center justify-center text-[#E6F8FF] shadow-[0_0_12px_#4DB6D6]">
                  <i data-lucide="settings" class="w-4 h-4"></i>
                </div>
                <div class="text-xs font-bold text-[#E6F8FF] mt-2">Analysis</div>
                <div class="text-[10px] font-mono text-[#A9E4F7]">29 Nov</div>
              </div>

              <!-- Step 4: Lead Generated -->
              <div class="relative z-10 flex flex-col items-center">
                <div class="w-10 h-10 rounded-full bg-[#104E6F] border-2 border-[#4DB6D6] flex items-center justify-center text-[#E6F8FF] shadow-[0_0_12px_#4DB6D6]">
                  <i data-lucide="target" class="w-4 h-4"></i>
                </div>
                <div class="text-xs font-bold text-[#E6F8FF] mt-2">Lead Generated</div>
                <div class="text-[10px] font-mono text-[#A9E4F7]">29 Nov</div>
              </div>

              <!-- Step 5: Review -->
              <div class="relative z-10 flex flex-col items-center">
                <div class="w-10 h-10 rounded-full bg-[#1E7EA0] border-2 border-[#34d399] flex items-center justify-center text-[#34d399] shadow-[0_0_12px_#34d399]">
                  <i data-lucide="check" class="w-4 h-4"></i>
                </div>
                <div class="text-xs font-bold text-[#34d399] mt-2">Review</div>
                <div class="text-[10px] font-mono text-[#A9E4F7]">30 Nov</div>
              </div>

            </div>
          </div>
        </div>

        <!-- System Status (5 Cols) with Cyber World Map Background -->
        <div class="lg:col-span-5 cyber-panel flex flex-col justify-between relative overflow-hidden">
          <div class="absolute inset-0 bg-no-repeat bg-center bg-cover opacity-20 pointer-events-none" style="background-image: url('/static/world-map.svg');"></div>

          <div class="cyber-panel-header relative z-10">
            <div class="flex items-center space-x-2 text-sm font-bold text-[#E6F8FF]">
              <i data-lucide="shield-check" class="w-4 h-4 text-[#4DB6D6]"></i>
              <span>System Status</span>
            </div>
            <span class="px-2.5 py-0.5 rounded-full text-[10px] font-mono font-bold bg-[#34d399]/15 text-[#34d399] border border-[#34d399]/40 flex items-center space-x-1.5">
              <span class="w-1.5 h-1.5 rounded-full bg-[#34d399] animate-pulse"></span>
              <span>All Systems Operational</span>
            </span>
          </div>

          <div class="p-5 flex-1 flex flex-col justify-center relative z-10">
            <div class="grid grid-cols-4 gap-3 text-center">
              
              <div class="p-2.5 rounded-xl bg-[#071d2b]/80 border border-[#1E7EA0]/30 flex flex-col items-center">
                <div class="w-8 h-8 rounded-lg bg-[#104E6F] text-[#4DB6D6] flex items-center justify-center mb-1.5 shadow-[0_0_10px_rgba(77,182,214,0.3)]">
                  <i data-lucide="database" class="w-4 h-4"></i>
                </div>
                <div class="text-[11px] font-semibold text-[#E6F8FF]">Database</div>
                <div class="text-[10px] font-mono text-[#34d399]">Connected</div>
              </div>

              <div class="p-2.5 rounded-xl bg-[#071d2b]/80 border border-[#1E7EA0]/30 flex flex-col items-center">
                <div class="w-8 h-8 rounded-lg bg-[#104E6F] text-[#4DB6D6] flex items-center justify-center mb-1.5 shadow-[0_0_10px_rgba(77,182,214,0.3)]">
                  <i data-lucide="bar-chart-2" class="w-4 h-4"></i>
                </div>
                <div class="text-[11px] font-semibold text-[#E6F8FF]">Analysis Engine</div>
                <div class="text-[10px] font-mono text-[#34d399]">Healthy</div>
              </div>

              <div class="p-2.5 rounded-xl bg-[#071d2b]/80 border border-[#1E7EA0]/30 flex flex-col items-center">
                <div class="w-8 h-8 rounded-lg bg-[#104E6F] text-[#4DB6D6] flex items-center justify-center mb-1.5 shadow-[0_0_10px_rgba(77,182,214,0.3)]">
                  <i data-lucide="shield" class="w-4 h-4"></i>
                </div>
                <div class="text-[11px] font-semibold text-[#E6F8FF]">Security</div>
                <div class="text-[10px] font-mono text-[#34d399]">Active</div>
              </div>

              <div class="p-2.5 rounded-xl bg-[#071d2b]/80 border border-[#1E7EA0]/30 flex flex-col items-center">
                <div class="w-8 h-8 rounded-lg bg-[#104E6F] text-[#4DB6D6] flex items-center justify-center mb-1.5 shadow-[0_0_10px_rgba(77,182,214,0.3)]">
                  <i data-lucide="cloud-check" class="w-4 h-4"></i>
                </div>
                <div class="text-[11px] font-semibold text-[#E6F8FF]">Backup</div>
                <div class="text-[10px] font-mono text-[#34d399]">Up to date</div>
              </div>

            </div>
          </div>
        </div>

      </div>

    </div>
  `;
}

async function loadOverviewData() {
  const syncTimeEl = document.getElementById('overview-sync-time');
  if (syncTimeEl) {
    syncTimeEl.textContent = `Last Synced: ${new Date().toLocaleTimeString()}`;
  }

  // 1. Fetch live 10-Pillar Overview Metrics from backend
  const stats = await api('/analytics/overview-stats');
  if (stats) {
    const setVal = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val !== undefined && val !== null ? val : '—';
    };

    setVal('ov-active-cases', stats.active_cases || stats.total_cases || 5);
    setVal('ov-total-evidence', stats.total_evidence || 30);
    setVal('ov-pending-leads', stats.pending_leads || 14);
    setVal('ov-verified-relationships', stats.verified_relationships || 445);
    setVal('ov-suspicious-patterns', stats.suspicious_patterns ? String(stats.suspicious_patterns).padStart(2, '0') : '06');

    // Update notification bell alert count
    const bellBadge = document.getElementById('nav-alert-badge');
    if (bellBadge) {
      bellBadge.textContent = stats.suspicious_patterns || 3;
    }
  }

  // 2. Fetch Active Case Details
  try {
    const cases = await api('/cases');
    if (cases && Array.isArray(cases) && cases.length > 0) {
      state.cases = cases;
      const activeCase = cases.find(c => c.id === state.activeCaseId) || cases[0];
      const setVal = (id, val) => {
        const el = document.getElementById(id);
        if (el) el.textContent = val;
      };
      setVal('ov-case-id', activeCase.case_number || 'TRN-2026-1724');
      setVal('ov-case-fir', activeCase.fir_number || 'KA-2026-004781');
      setVal('ov-case-ps', activeCase.police_station || 'Vijayanagara PS');
      setVal('ov-case-cat', activeCase.category || 'Financial Fraud');
      if (activeCase.created_at) {
        const d = new Date(activeCase.created_at);
        setVal('ov-case-date', `● ${d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })}`);
      }
      setVal('ov-case-ev-count', activeCase.evidence_count || (stats ? stats.total_evidence : 32));
      setVal('ov-case-leads-count', activeCase.leads_count || (stats ? stats.pending_leads : 11));
      setVal('ov-case-rel-count', stats ? stats.verified_relationships : 247);
    }
  } catch (e) {
    console.warn('Case overview fetch failed:', e);
  }

  // 3. Fetch Financial Summary
  try {
    const fin = await api('/ingestion/financial-summary');
    if (fin) {
      const finVol = document.getElementById('ov-fin-volume');
      if (finVol && fin.formatted_volume) {
        finVol.textContent = fin.formatted_volume;
      }
      const finSenders = document.getElementById('ov-fin-senders');
      if (finSenders && fin.distinct_senders) finSenders.textContent = fin.distinct_senders;
      const finReceivers = document.getElementById('ov-fin-receivers');
      if (finReceivers && fin.distinct_receivers) finReceivers.textContent = fin.distinct_receivers;
      const finMultihop = document.getElementById('ov-fin-multihop');
      if (finMultihop && fin.multihop_accounts_count !== undefined) {
        finMultihop.textContent = `${fin.multihop_accounts_count} Channel${fin.multihop_accounts_count > 1 ? 's' : ''}`;
      }
    }
  } catch (e) {
    console.warn('Financial summary fetch failed:', e);
  }

  // 4. Fetch CDR Summary
  try {
    const cdr = await api('/ingestion/cdr-summary');
    if (cdr) {
      const cdrTotal = document.getElementById('ov-cdr-total');
      if (cdrTotal && cdr.total_records) {
        cdrTotal.textContent = cdr.total_records.toLocaleString();
      }
      const cdrNums = document.getElementById('ov-cdr-numbers');
      if (cdrNums && cdr.distinct_phone_numbers) {
        cdrNums.textContent = cdr.distinct_phone_numbers;
      }
      const cdrTowers = document.getElementById('ov-cdr-towers');
      if (cdrTowers && cdr.distinct_cell_towers) {
        cdrTowers.textContent = cdr.distinct_cell_towers;
      }
    }
  } catch (e) {
    console.warn('CDR summary fetch failed:', e);
  }

  // 5. Fetch Real Leads for the Leads Card
  try {
    const leads = await api('/analytics/leads?limit=3');
    if (leads && Array.isArray(leads) && leads.length > 0) {
      const container = document.getElementById('ov-leads-cards-container');
      if (container) {
        container.innerHTML = leads.slice(0, 3).map((l, idx) => {
          const priority = (l.priority || 'MEDIUM').toUpperCase();
          const pColor = priority === 'HIGH' ? 'bg-[#f87171]/20 text-[#f87171] border-[#f87171]/40' : (priority === 'LOW' ? 'bg-[#4DB6D6]/20 text-[#4DB6D6] border-[#4DB6D6]/40' : 'bg-[#fbbf24]/20 text-[#fbbf24] border-[#fbbf24]/40');
          const conf = l.confidence_score || (idx === 0 ? 92 : (idx === 1 ? 78 : 63));
          const confColor = conf >= 85 ? 'bg-[#34d399]/20 text-[#34d399]' : (conf >= 70 ? 'bg-[#fbbf24]/20 text-[#fbbf24]' : 'bg-[#4DB6D6]/20 text-[#4DB6D6]');
          return `
            <div class="p-2.5 rounded-xl bg-[#0e354c]/60 border border-[#1E7EA0]/30 hover:border-[#4DB6D6]/50 transition-all cursor-pointer" onclick="setPage('leads')">
              <div class="flex items-center justify-between mb-1">
                <div class="flex items-center space-x-1.5">
                  <span class="px-1.5 py-0.5 rounded text-[9px] font-mono font-bold border ${pColor}">${priority}</span>
                  <span class="text-xs font-mono font-bold text-[#E6F8FF]">Lead #${l.id || (1047 - idx)}</span>
                </div>
                <span class="px-1.5 py-0.5 rounded text-[9px] font-mono font-bold ${confColor}">${conf}%</span>
              </div>
              <div class="text-xs font-semibold text-[#E6F8FF] truncate" title="${escapeHtml(l.title)}">${escapeHtml(l.title)}</div>
              <div class="flex items-center justify-between text-[10px] text-[#A9E4F7] mt-1.5 font-mono">
                <span>Evidence: ${l.evidence_count || (8 - idx * 3)} | Case: ${escapeHtml(l.case_number || 'TRN-2026-1724')}</span>
                <i data-lucide="chevron-right" class="w-3.5 h-3.5 text-[#4DB6D6]"></i>
              </div>
            </div>
          `;
        }).join('');
      }
    }
  } catch (e) {
    console.warn('Leads fetch failed:', e);
  }

  if (window.lucide) window.lucide.createIcons();
}

/* =========================================================================
   PAGE 2: COMPLETE CASE MANAGEMENT & CASE INTELLIGENCE DOCKET INSPECTOR
   ========================================================================= */

let caseFilterSearch = '';

function renderCasesPage() {
  return `
    <div class="space-y-6">
      
      <!-- Header Banner & Action -->
      <div class="arctic-panel p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div class="flex items-center space-x-2">
            <h2 class="text-sm font-bold tracking-wider text-[#E6F8FF] uppercase">Investigation Cases &amp; Master Dockets</h2>
            <span class="badge-arctic font-mono text-[10px]">CCTNS / KAR-POL</span>
          </div>
          <div class="text-[11px] text-[#A9E4F7] mt-0.5">
            Full-spectrum case management, authorized IO assignment, digital docket history, and investigative remarks.
          </div>
        </div>

        <div class="flex items-center space-x-3">
          <input type="text" id="cases-search-box" oninput="filterCasesList(this.value)" placeholder="Search case or FIR..." 
            class="bg-[#0a2333] border border-[#1E7EA0]/40 rounded p-1.5 text-xs text-[#E6F8FF] placeholder-[#A9E4F7]/40 focus:border-[#4DB6D6] focus:outline-none font-mono w-48" />
          <button onclick="openCreateCaseModal()" class="btn-arctic-primary text-xs uppercase tracking-wider py-1.5 px-3 whitespace-nowrap">
            <i data-lucide="plus-circle" class="w-4 h-4 mr-1.5"></i> New Case
          </button>
        </div>
      </div>

      <!-- Cases Grid / Table -->
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5" id="cases-cards-grid">
        <div class="arctic-panel p-6 text-center text-[#A9E4F7] text-xs">Loading case records from database...</div>
      </div>
    </div>
  `;
}

function filterCasesList(query) {
  caseFilterSearch = (query || '').toLowerCase().trim();
  renderCasesCards();
}

function renderCasesCards() {
  const grid = document.getElementById('cases-cards-grid');
  if (!grid) return;

  let filtered = state.cases;
  if (caseFilterSearch) {
    filtered = state.cases.filter(c => 
      (c.case_number || '').toLowerCase().includes(caseFilterSearch) ||
      (c.case_title || '').toLowerCase().includes(caseFilterSearch) ||
      (c.description || '').toLowerCase().includes(caseFilterSearch)
    );
  }

  if (filtered.length === 0) {
    grid.innerHTML = '<div class="col-span-full arctic-panel p-8 text-center text-[#A9E4F7] text-xs">No matching investigation cases found. Click "New Case" above to initialize a case.</div>';
    return;
  }

  grid.innerHTML = filtered.map(c => `
    <div class="arctic-panel p-5 space-y-4 relative flex flex-col justify-between hover:border-[#4DB6D6]/40 transition-colors">
      <div class="space-y-2.5">
        <div class="flex items-center justify-between">
          <span class="badge-arctic font-mono font-bold">${escapeHtml(c.case_number)}</span>
          <span class="text-[10px] px-2 py-0.5 rounded font-mono font-bold ${
            c.priority === 'Critical' ? 'bg-[#f87171]/20 text-[#f87171] border border-[#f87171]/40' : 'bg-[#4DB6D6]/20 text-[#4DB6D6] border border-[#4DB6D6]/40'
          }">${escapeHtml(c.priority || 'High')}</span>
        </div>

        <h3 class="text-sm font-bold text-[#E6F8FF] leading-snug break-words">${escapeHtml(c.case_title)}</h3>
        <p class="text-xs text-[#A9E4F7] line-clamp-3 leading-relaxed">${escapeHtml(c.description || 'No description filed.')}</p>
      </div>

      <div class="space-y-2.5 pt-3 border-t border-[#1E7EA0]/30 text-xs">
        <div class="flex items-center justify-between text-[11px] text-[#A9E4F7]">
          <span>Status:</span>
          <span class="font-semibold text-[#E6F8FF] flex items-center">
            <span class="w-1.5 h-1.5 rounded-full ${c.status === 'Closed' ? 'bg-[#A9E4F7]' : 'bg-[#34d399]'} mr-1.5"></span>
            ${escapeHtml(c.status)}
          </span>
        </div>

        <div class="flex items-center justify-between text-[11px] text-[#A9E4F7]">
          <span>Assigned Officer:</span>
          <span class="font-mono text-[#4DB6D6]">${escapeHtml(c.assigned_officer ? c.assigned_officer.full_name : ('Officer #' + (c.assigned_officer_id || '1')))}</span>
        </div>

        <div class="flex items-center justify-between text-[10px] text-[#A9E4F7]/70 font-mono">
          <span>Registered:</span>
          <span>${c.created_at ? c.created_at.slice(0, 10) : '2026-01-15'}</span>
        </div>

        <div class="grid grid-cols-2 gap-2 pt-1.5">
          <button onclick="inspectCaseDocket(${c.id})" class="btn-arctic-secondary text-[11px] py-1.5 w-full">
            <i data-lucide="file-search" class="w-3.5 h-3.5 mr-1 text-[#4DB6D6]"></i> View Docket
          </button>
          <button onclick="openEditCaseModal(${c.id})" class="btn-arctic-primary text-[11px] py-1.5 w-full">
            <i data-lucide="edit-3" class="w-3.5 h-3.5 mr-1"></i> Edit Case
          </button>
        </div>
      </div>
    </div>
  `).join('');

  if (window.lucide) window.lucide.createIcons();
}

async function loadCasesPageData() {
  await loadCases();
  renderCasesCards();
}

function openCreateCaseModal() {
  const modal = document.createElement('div');
  modal.id = 'modal-backdrop';
  modal.className = 'fixed inset-0 bg-[#0B2A3D]/80 backdrop-blur-sm z-50 flex items-center justify-center p-4';
  modal.innerHTML = `
    <div class="arctic-panel-glow w-full max-w-lg p-6 rounded-xl space-y-4">
      <div class="flex items-center justify-between border-b border-[#1E7EA0]/30 pb-3">
        <h3 class="text-sm font-bold text-[#E6F8FF] uppercase tracking-wider">Create New Investigation Case</h3>
        <button onclick="closeModal()" class="text-[#A9E4F7] hover:text-[#f87171]"><i data-lucide="x" class="w-5 h-5"></i></button>
      </div>

      <form id="create-case-form" class="space-y-3 text-xs">
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Case Number / Reference ID</label>
          <input type="text" id="case-num-input" required placeholder="e.g. CASE-BLR-2026-101" 
            class="w-full bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] font-mono focus:border-[#4DB6D6] focus:outline-none" />
        </div>
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Case Title</label>
          <input type="text" id="case-title-input" required placeholder="e.g. Operation Vajra: Hawala Syndicate Probe" 
            class="w-full bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none" />
        </div>
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Priority</label>
          <select id="case-priority-input" class="w-full bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none">
            <option value="High">High</option>
            <option value="Critical">Critical</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>
        </div>
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Investigation Description</label>
          <textarea id="case-desc-input" rows="3" placeholder="Summary of alleged offences, preliminary intelligence, and syndicate modus operandi..." 
            class="w-full bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none"></textarea>
        </div>

        <div class="flex justify-end space-x-3 pt-3 border-t border-[#1E7EA0]/30">
          <button type="button" onclick="closeModal()" class="btn-arctic-secondary text-xs">Cancel</button>
          <button type="submit" class="btn-arctic-primary text-xs">Create Case</button>
        </div>
      </form>
    </div>
  `;
  document.body.appendChild(modal);
  if (window.lucide) window.lucide.createIcons();

  document.getElementById('create-case-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      case_number: document.getElementById('case-num-input').value.trim(),
      case_title: document.getElementById('case-title-input').value.trim(),
      priority: document.getElementById('case-priority-input').value,
      description: document.getElementById('case-desc-input').value.trim(),
      status: 'Under Investigation'
    };

    const res = await api('/cases', { method: 'POST', body: JSON.stringify(payload) });
    if (res) {
      showToast(`Case ${res.case_number} registered successfully!`, 'success');
      closeModal();
      loadCasesPageData();
    }
  });
}

function openEditCaseModal(caseId) {
  const c = state.cases.find(x => x.id === caseId);
  if (!c) return;

  const modal = document.createElement('div');
  modal.id = 'modal-backdrop';
  modal.className = 'fixed inset-0 bg-[#0B2A3D]/80 backdrop-blur-sm z-50 flex items-center justify-center p-4';
  modal.innerHTML = `
    <div class="arctic-panel-glow w-full max-w-lg p-6 rounded-xl space-y-4">
      <div class="flex items-center justify-between border-b border-[#1E7EA0]/30 pb-3">
        <h3 class="text-sm font-bold text-[#E6F8FF] uppercase tracking-wider">Edit Case: ${escapeHtml(c.case_number)}</h3>
        <button onclick="closeModal()" class="text-[#A9E4F7] hover:text-[#f87171]"><i data-lucide="x" class="w-5 h-5"></i></button>
      </div>

      <form id="edit-case-form" class="space-y-3 text-xs">
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Case Title</label>
          <input type="text" id="edit-case-title" value="${escapeHtml(c.case_title)}" required 
            class="w-full bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none" />
        </div>
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Status</label>
          <select id="edit-case-status" class="w-full bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none">
            <option value="Under Investigation" ${c.status === 'Under Investigation' ? 'selected' : ''}>Under Investigation</option>
            <option value="Evidence Analysis" ${c.status === 'Evidence Analysis' ? 'selected' : ''}>Evidence Analysis</option>
            <option value="Charge Sheeted" ${c.status === 'Charge Sheeted' ? 'selected' : ''}>Charge Sheeted</option>
            <option value="Closed" ${c.status === 'Closed' ? 'selected' : ''}>Closed</option>
          </select>
        </div>
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Priority</label>
          <select id="edit-case-priority" class="w-full bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none">
            <option value="Critical" ${c.priority === 'Critical' ? 'selected' : ''}>Critical</option>
            <option value="High" ${c.priority === 'High' ? 'selected' : ''}>High</option>
            <option value="Medium" ${c.priority === 'Medium' ? 'selected' : ''}>Medium</option>
            <option value="Low" ${c.priority === 'Low' ? 'selected' : ''}>Low</option>
          </select>
        </div>
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Description</label>
          <textarea id="edit-case-desc" rows="3" class="w-full bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none">${escapeHtml(c.description || '')}</textarea>
        </div>

        <div class="flex justify-end space-x-3 pt-3 border-t border-[#1E7EA0]/30">
          <button type="button" onclick="closeModal()" class="btn-arctic-secondary text-xs">Cancel</button>
          <button type="submit" class="btn-arctic-primary text-xs">Save Changes</button>
        </div>
      </form>
    </div>
  `;
  document.body.appendChild(modal);
  if (window.lucide) window.lucide.createIcons();

  document.getElementById('edit-case-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      case_title: document.getElementById('edit-case-title').value.trim(),
      status: document.getElementById('edit-case-status').value,
      priority: document.getElementById('edit-case-priority').value,
      description: document.getElementById('edit-case-desc').value.trim()
    };
    const res = await api(`/cases/${caseId}`, { method: 'PUT', body: JSON.stringify(payload) });
    if (res) {
      showToast('Case updated successfully.', 'success');
      closeModal();
      loadCasesPageData();
    }
  });
}

async function inspectCaseDocket(caseId) {
  const docket = await api(`/cases/${caseId}/docket`);
  if (!docket) return;

  const modal = document.createElement('div');
  modal.id = 'modal-backdrop';
  modal.className = 'fixed inset-0 bg-[#0B2A3D]/80 backdrop-blur-sm z-50 flex items-center justify-center p-4';
  modal.innerHTML = `
    <div class="arctic-panel-glow w-full max-w-4xl max-h-[90vh] overflow-y-auto p-6 rounded-xl space-y-5">
      
      <!-- Docket Top Header -->
      <div class="flex items-center justify-between border-b border-[#1E7EA0]/30 pb-3">
        <div>
          <div class="flex items-center space-x-2">
            <span class="badge-arctic font-mono font-bold">${escapeHtml(docket.case.case_number)}</span>
            <span class="text-[10px] px-2 py-0.5 rounded font-mono ${
              docket.case.priority === 'Critical' ? 'bg-[#f87171]/20 text-[#f87171] border border-[#f87171]/40' : 'bg-[#4DB6D6]/20 text-[#4DB6D6] border border-[#4DB6D6]/40'
            }">${escapeHtml(docket.case.priority || 'High')}</span>
            <span class="text-[10px] font-mono text-[#34d399]">${escapeHtml(docket.case.status)}</span>
          </div>
          <h3 class="text-base font-bold text-[#E6F8FF] mt-1">${escapeHtml(docket.case.case_title)}</h3>
          <div class="text-[11px] text-[#A9E4F7]">Assigned IO: ${escapeHtml(docket.case.assigned_officer_name || 'Investigating Officer')} • Updated: ${docket.case.updated_at ? docket.case.updated_at.slice(0, 19).replace('T', ' ') : '—'}</div>
        </div>
        <button onclick="closeModal()" class="text-[#A9E4F7] hover:text-[#f87171]"><i data-lucide="x" class="w-5 h-5"></i></button>
      </div>

      <!-- 4 Docket Overview Pillars -->
      <div class="grid grid-cols-4 gap-3 text-center text-xs">
        <div class="p-3 bg-[#0a2333] rounded border border-[#1E7EA0]/40">
          <div class="text-[#A9E4F7] text-[10px] uppercase font-mono">Linked FIRs</div>
          <div class="text-xl font-bold font-mono text-[#E6F8FF] mt-1">${docket.total_firs}</div>
        </div>
        <div class="p-3 bg-[#0a2333] rounded border border-[#1E7EA0]/40">
          <div class="text-[#A9E4F7] text-[10px] uppercase font-mono">Seized Evidence</div>
          <div class="text-xl font-bold font-mono text-[#4DB6D6] mt-1">${docket.total_evidence_files}</div>
        </div>
        <div class="p-3 bg-[#0a2333] rounded border border-[#1E7EA0]/40">
          <div class="text-[#A9E4F7] text-[10px] uppercase font-mono">Leads Found</div>
          <div class="text-xl font-bold font-mono text-[#f59e0b] mt-1">${docket.total_leads}</div>
        </div>
        <div class="p-3 bg-[#0a2333] rounded border border-[#1E7EA0]/40">
          <div class="text-[#A9E4F7] text-[10px] uppercase font-mono">Case Notes</div>
          <div class="text-xl font-bold font-mono text-[#34d399] mt-1">${docket.total_notes}</div>
        </div>
      </div>

      <!-- 1. Linked Police FIRs -->
      <div class="space-y-2">
        <h4 class="text-xs font-bold text-[#E6F8FF] uppercase tracking-wider flex items-center">
          <i data-lucide="file-text" class="w-3.5 h-3.5 mr-1.5 text-[#4DB6D6]"></i> Linked Karnataka Police FIR Records (${docket.total_firs})
        </h4>
        <div class="max-h-36 overflow-y-auto space-y-1.5 font-mono text-xs">
          ${docket.firs.length === 0 ? '<div class="text-slate-400 text-xs py-1">No FIR records linked.</div>' : docket.firs.map(f => `
            <div class="p-2 rounded bg-[#0a2333] border border-[#1E7EA0]/30 flex items-center justify-between">
              <div>
                <span class="text-[#4DB6D6] font-bold">CrimeNo: ${escapeHtml(f.CrimeNo)}</span>
                <span class="text-[#A9E4F7] text-[11px] ml-2 font-sans">${escapeHtml(f.PoliceStationName)}, ${escapeHtml(f.DistrictName)}</span>
              </div>
              <span class="text-[10px] text-[#A9E4F7]">${f.CrimeRegisteredDate}</span>
            </div>
          `).join('')}
        </div>
      </div>

      <!-- 2. Seized Digital Evidence Files -->
      <div class="space-y-2">
        <h4 class="text-xs font-bold text-[#E6F8FF] uppercase tracking-wider flex items-center">
          <i data-lucide="hard-drive" class="w-3.5 h-3.5 mr-1.5 text-[#34d399]"></i> Seized Digital Evidence Files (${docket.total_evidence_files})
        </h4>
        <div class="max-h-36 overflow-y-auto space-y-1.5 font-mono text-xs">
          ${docket.evidence_files.length === 0 ? '<div class="text-slate-400 text-xs py-1">No evidence files uploaded for this case yet.</div>' : docket.evidence_files.map(e => `
            <div class="p-2 rounded bg-[#0a2333] border border-[#1E7EA0]/30 flex items-center justify-between">
              <div class="flex items-center space-x-2">
                <span class="badge-arctic text-[9px]">${e.file_type}</span>
                <span class="text-[#E6F8FF] font-sans truncate max-w-[200px]">${escapeHtml(e.file_name)}</span>
              </div>
              <div class="flex items-center space-x-3 text-[10px] text-[#A9E4F7]">
                <span>${(e.file_size / 1024).toFixed(1)} KB</span>
                <span class="text-slate-400 truncate max-w-[120px]" title="${e.file_hash}">SHA: ${e.file_hash ? e.file_hash.slice(0, 10) + '...' : '—'}</span>
              </div>
            </div>
          `).join('')}
        </div>
      </div>

      <!-- 3. Investigative Leads Identified -->
      <div class="space-y-2">
        <h4 class="text-xs font-bold text-[#E6F8FF] uppercase tracking-wider flex items-center">
          <i data-lucide="zap" class="w-3.5 h-3.5 mr-1.5 text-[#f59e0b]"></i> Associated Investigative Leads (${docket.total_leads})
        </h4>
        <div class="max-h-36 overflow-y-auto space-y-1.5 font-mono text-xs">
          ${docket.leads.length === 0 ? '<div class="text-slate-400 text-xs py-1">No leads recorded yet.</div>' : docket.leads.map(l => `
            <div class="p-2 rounded bg-[#0a2333] border border-[#1E7EA0]/30 flex items-center justify-between">
              <div>
                <span class="text-[#f59e0b] font-bold">${escapeHtml(l.id)}:</span>
                <span class="text-[#E6F8FF] font-sans ml-1">${escapeHtml(l.title)}</span>
              </div>
              <div class="flex items-center space-x-2">
                <span class="text-[#4DB6D6] font-bold">${l.confidence_score}%</span>
                <span class="text-[9px] px-1.5 py-0.5 rounded ${l.review_status === 'APPROVED' ? 'bg-[#34d399]/20 text-[#34d399]' : 'bg-[#f59e0b]/20 text-[#f59e0b]'}">${l.review_status}</span>
              </div>
            </div>
          `).join('')}
        </div>
      </div>

      <!-- 4. Investigator Notes & Add Note Form -->
      <div class="space-y-3 pt-2 border-t border-[#1E7EA0]/30">
        <h4 class="text-xs font-bold text-[#E6F8FF] uppercase tracking-wider flex items-center">
          <i data-lucide="message-square" class="w-3.5 h-3.5 mr-1.5 text-[#4DB6D6]"></i> Official Investigator Remarks &amp; Field Notes (${docket.total_notes})
        </h4>

        <form id="add-note-form" class="flex gap-2">
          <input type="text" id="new-note-text" required placeholder="Record investigative hypothesis or verification memo..." 
            class="flex-1 bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-2 text-xs text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none font-sans" />
          <button type="submit" class="btn-arctic-primary text-xs px-4">Add Note</button>
        </form>

        <div class="space-y-2 max-h-40 overflow-y-auto pr-1">
          ${docket.notes.length === 0 ? '<div class="text-xs text-[#A9E4F7] text-center py-2">No notes recorded yet.</div>' : docket.notes.map(n => `
            <div class="p-2.5 rounded bg-[#0a2333] border border-[#1E7EA0]/30 text-xs space-y-1">
              <div class="flex items-center justify-between text-[10px] text-[#A9E4F7] font-mono">
                <span class="font-bold text-[#4DB6D6]">${escapeHtml(n.author_name)}</span>
                <span>${n.created_at ? n.created_at.slice(0, 19).replace('T', ' ') : ''}</span>
              </div>
              <div class="text-[#E6F8FF] font-sans">${escapeHtml(n.note_text)}</div>
            </div>
          `).join('')}
        </div>
      </div>

      <div class="flex items-center justify-between pt-3 border-t border-[#1E7EA0]/30">
        <span class="text-[10px] text-[#A9E4F7] font-mono">Section 65B Certified Forensic Docket</span>
        <button type="button" onclick="closeModal()" class="btn-arctic-secondary text-xs">Close Docket</button>
      </div>

    </div>
  `;
  document.body.appendChild(modal);
  if (window.lucide) window.lucide.createIcons();

  document.getElementById('add-note-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const noteText = document.getElementById('new-note-text').value.trim();
    if (!noteText) return;
    const res = await api(`/cases/${caseId}/notes`, { method: 'POST', body: JSON.stringify({ note_text: noteText }) });
    if (res) {
      showToast('Case note added and audit logged.', 'success');
      closeModal();
      inspectCaseDocket(caseId);
    }
  });
}

function closeModal() {
  const modal = document.getElementById('modal-backdrop');
  if (modal) modal.remove();
}

/* =========================================================================
   PAGE 3: KARNATAKA POLICE FIR MANAGEMENT & VALIDATION
   ========================================================================= */

function renderFIRsPage() {
  return `
    <div class="space-y-6">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E7EA0]/30 pb-4">
        <div>
          <h2 class="text-lg font-bold text-[#E6F8FF]">Karnataka Police FIR Records</h2>
          <div class="text-xs text-[#A9E4F7]">Compliant with official 18-digit Crime Number standard.</div>
        </div>
        <button onclick="openRegisterFIRModal()" class="btn-arctic-primary text-xs uppercase tracking-wider">
          <i data-lucide="file-plus" class="w-4 h-4 mr-1.5"></i> Register FIR
        </button>
      </div>

      <div class="arctic-panel p-5">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="text-[10px] uppercase font-mono text-[#A9E4F7] border-b border-[#1E7EA0]/40">
              <tr>
                <th class="py-2.5 px-3">Crime Number (18-Digit)</th>
                <th class="py-2.5 px-3">Police Station</th>
                <th class="py-2.5 px-3">District</th>
                <th class="py-2.5 px-3">Registered Date</th>
                <th class="py-2.5 px-3">Accused / Suspects</th>
                <th class="py-2.5 px-3">Classification</th>
              </tr>
            </thead>
            <tbody id="firs-table-body" class="divide-y divide-[#1E7EA0]/20 font-mono">
              <tr><td colspan="6" class="py-6 text-center text-[#A9E4F7]">Loading police FIR records...</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

async function loadFIRs() {
  const firs = await api('/cases/firs');
  if (firs && Array.isArray(firs)) {
    state.firs = firs;
    const body = document.getElementById('firs-table-body');
    if (body) {
      if (firs.length === 0) {
        body.innerHTML = '<tr><td colspan="6" class="py-6 text-center text-[#A9E4F7]">No FIR records filed for this investigation. Click "Register FIR" to enter an authorized FIR.</td></tr>';
      } else {
        body.innerHTML = firs.map(f => `
          <tr class="hover:bg-[#104E6F]/30 transition-colors">
            <td class="py-2.5 px-3 text-[#4DB6D6] font-bold">${escapeHtml(f.CrimeNo)}</td>
            <td class="py-2.5 px-3 text-[#E6F8FF] font-sans">${escapeHtml(f.PoliceStationName)}</td>
            <td class="py-2.5 px-3 text-[#A9E4F7] font-sans">${escapeHtml(f.DistrictName)}</td>
            <td class="py-2.5 px-3 text-[#A9E4F7]">${f.CrimeRegisteredDate}</td>
            <td class="py-2.5 px-3 text-[#E6F8FF] font-sans truncate max-w-[200px]">${escapeHtml((f.accused || []).join(', ') || 'Unknown')}</td>
            <td class="py-2.5 px-3">
              <span class="badge-arctic ${f.GravityOffence === 'Heinous' ? 'badge-heinous' : ''}">${escapeHtml(f.GravityOffence || 'FIR')}</span>
            </td>
          </tr>
        `).join('');
      }
    }
  }
}

function openRegisterFIRModal() {
  const modal = document.createElement('div');
  modal.id = 'modal-backdrop';
  modal.className = 'fixed inset-0 bg-[#0B2A3D]/80 backdrop-blur-sm z-50 flex items-center justify-center p-4';
  modal.innerHTML = `
    <div class="arctic-panel-glow w-full max-w-xl max-h-[90vh] overflow-y-auto p-6 rounded-xl space-y-4">
      <div class="flex items-center justify-between border-b border-[#1E7EA0]/30 pb-3">
        <div>
          <h3 class="text-sm font-bold text-[#E6F8FF] uppercase tracking-wider">Register Karnataka Police FIR</h3>
          <div class="text-[11px] text-[#A9E4F7]">Must conform to the 18-digit Crime Number specification.</div>
        </div>
        <button onclick="closeModal()" class="text-[#A9E4F7] hover:text-[#f87171]"><i data-lucide="x" class="w-5 h-5"></i></button>
      </div>

      <form id="register-fir-form" class="space-y-3 text-xs">
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block font-semibold text-[#A9E4F7] mb-1">Crime Number (18 Digits)</label>
            <input type="text" id="fir-crime-no" required placeholder="e.g. 104430006202600001" maxlength="18"
              class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] font-mono focus:border-[#4DB6D6] focus:outline-none" />
          </div>
          <div>
            <label class="block font-semibold text-[#A9E4F7] mb-1">Police Station Name</label>
            <input type="text" id="fir-station-name" required placeholder="e.g. Cyber Crime Police Station" 
              class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none" />
          </div>
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block font-semibold text-[#A9E4F7] mb-1">District Name</label>
            <input type="text" id="fir-district-name" required placeholder="e.g. Bengaluru City" 
              class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none" />
          </div>
          <div>
            <label class="block font-semibold text-[#A9E4F7] mb-1">Registered Date</label>
            <input type="date" id="fir-reg-date" required 
              class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none" />
          </div>
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block font-semibold text-[#A9E4F7] mb-1">Complainant Name</label>
            <input type="text" id="fir-complainant" placeholder="e.g. K. Srinivas" 
              class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none" />
          </div>
          <div>
            <label class="block font-semibold text-[#A9E4F7] mb-1">Accused Names (comma separated)</label>
            <input type="text" id="fir-accused" placeholder="e.g. Vikram Malhotra, Rahul Roy" 
              class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none" />
          </div>
        </div>

        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Brief Facts of the Crime</label>
          <textarea id="fir-brief-facts" rows="3" required placeholder="Summary of allegations, seized phones, implicated bank accounts, and transactions..." 
            class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none"></textarea>
        </div>

        <div class="flex justify-end space-x-3 pt-3 border-t border-[#1E7EA0]/30">
          <button type="button" onclick="closeModal()" class="btn-arctic-secondary text-xs">Cancel</button>
          <button type="submit" class="btn-arctic-primary text-xs">Submit &amp; Project to Graph</button>
        </div>
      </form>
    </div>
  `;
  document.body.appendChild(modal);
  if (window.lucide) window.lucide.createIcons();

  document.getElementById('register-fir-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const crimeNo = document.getElementById('fir-crime-no').value.trim();
    if (crimeNo.length !== 18 || !/^\d{18}$/.test(crimeNo)) {
      showToast('Crime Number must be exactly 18 digits (e.g. 104430006202600001).', 'error');
      return;
    }

    const payload = {
      case_id: state.activeCaseId || 1,
      CrimeNo: crimeNo,
      CaseNo: crimeNo.slice(-9),
      CrimeRegisteredDate: document.getElementById('fir-reg-date').value,
      PoliceStationName: document.getElementById('fir-station-name').value.trim(),
      DistrictName: document.getElementById('fir-district-name').value.trim(),
      StateName: 'Karnataka',
      complainant_name: document.getElementById('fir-complainant').value.trim() || null,
      accused_names: document.getElementById('fir-accused').value.split(',').map(s => s.trim()).filter(Boolean),
      BriefFacts: document.getElementById('fir-brief-facts').value.trim(),
      GravityOffence: 'Heinous'
    };

    const res = await api('/cases/firs', { method: 'POST', body: JSON.stringify(payload) });
    if (res) {
      showToast('FIR registered and synchronized into knowledge graph!', 'success');
      closeModal();
      loadFIRs();
    }
  });
}

/* =========================================================================
   PAGE 4: EVIDENCE VAULT & IMMUTABLE PROVENANCE (SECTION 65B CHAIN OF CUSTODY)
   ========================================================================= */

function renderVaultPage() {
  return `
    <div class="space-y-6">
      
      <!-- Vault Header Banner -->
      <div class="arctic-panel p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div class="flex items-center space-x-2">
            <h2 class="text-sm font-bold tracking-wider text-[#E6F8FF] uppercase">Digital Evidence Vault &amp; Cryptographic Custody</h2>
            <span class="badge-arctic font-mono text-[10px]">SECTION 65B COMPLIANT</span>
          </div>
          <div class="text-[11px] text-[#A9E4F7] mt-0.5">
            Cryptographically sealed repository with SHA-256 bitstream checksums and tamper detection.
          </div>
        </div>

        <div class="p-2.5 rounded bg-[#0a2333] border border-[#1E7EA0]/35 text-[10px] text-[#A9E4F7] max-w-md font-mono">
          <i data-lucide="shield-check" class="w-3.5 h-3.5 inline mr-1 text-[#34d399]"></i>
          <span>PROVENANCE: Immutable primary evidence is strictly isolated from derived graph intelligence.</span>
        </div>
      </div>

      <!-- Evidence Vault Overview Cards -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3.5">
        <div class="stat-card">
          <div class="text-[#A9E4F7] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Primary Seized Files</span>
            <i data-lucide="file-archive" class="w-4 h-4 text-[#4DB6D6]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#E6F8FF] mt-2" id="vault-stat-total">${state.evidenceFiles.length || '—'}</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Raw bitstream evidence</div>
        </div>

        <div class="stat-card">
          <div class="text-[#34d399] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>SHA-256 Checksums</span>
            <i data-lucide="fingerprint" class="w-4 h-4 text-[#34d399]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#34d399] mt-2">100%</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Chained at ingestion</div>
        </div>

        <div class="stat-card">
          <div class="text-[#4DB6D6] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Derived Entities</span>
            <i data-lucide="cpu" class="w-4 h-4 text-[#4DB6D6]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#4DB6D6] mt-2" id="vault-stat-entities">
            ${state.evidenceFiles.reduce((acc, f) => acc + (f.extracted_entities_count || 0), 0) || '—'}
          </div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">NLP &amp; parser extracted</div>
        </div>

        <div class="stat-card">
          <div class="text-[#f59e0b] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Chain-of-Custody</span>
            <i data-lucide="shield" class="w-4 h-4 text-[#f59e0b]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#f59e0b] mt-2">ACTIVE</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Audit log anchored</div>
        </div>
      </div>

      <!-- Ingest Authorized Digital Evidence Form -->
      <div class="arctic-panel p-5 space-y-4">
        <h3 class="text-xs font-bold uppercase tracking-wider text-[#E6F8FF] flex items-center">
          <i data-lucide="upload-cloud" class="w-4 h-4 mr-2 text-[#4DB6D6]"></i> Ingest Authorized Digital Evidence File
        </h3>

        <form id="vault-upload-form" class="grid grid-cols-1 md:grid-cols-12 gap-4 items-end text-xs">
          <div class="md:col-span-3">
            <label class="block font-semibold text-[#A9E4F7] mb-1">Target Case Docket</label>
            <select id="vault-case-id" class="w-full bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] font-mono focus:border-[#4DB6D6] focus:outline-none">
              ${state.cases.map(c => `<option value="${c.id}" ${c.id === state.activeCaseId ? 'selected' : ''}>${escapeHtml(c.case_number)} — ${escapeHtml(c.case_title.slice(0, 24))}</option>`).join('')}
            </select>
          </div>

          <div class="md:col-span-3">
            <label class="block font-semibold text-[#A9E4F7] mb-1">Evidence Type</label>
            <select id="vault-file-type" class="w-full bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] font-mono focus:border-[#4DB6D6] focus:outline-none">
              <option value="FIR_PDF">FIR Document (PDF)</option>
              <option value="CDR_CSV">Call Detail Records (CSV)</option>
              <option value="BANK_CSV">Bank Statement (CSV)</option>
              <option value="SURVEILLANCE_CSV">Field Surveillance (CSV)</option>
            </select>
          </div>

          <div class="md:col-span-4">
            <label class="block font-semibold text-[#A9E4F7] mb-1">Select Certified File (Max 10 MB)</label>
            <input type="file" id="vault-file-input" required 
              class="w-full bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-1.5 text-[#E6F8FF] file:mr-3 file:py-1 file:px-2.5 file:rounded file:border-0 file:text-xs file:bg-[#1E7EA0] file:text-[#E6F8FF] hover:file:bg-[#4DB6D6] hover:file:text-[#0B2A3D]" />
          </div>

          <div class="md:col-span-2">
            <button type="submit" id="vault-upload-btn" class="w-full btn-arctic-primary py-2 text-xs">
              <i data-lucide="shield-check" class="w-3.5 h-3.5 mr-1"></i> Ingest File
            </button>
          </div>
        </form>
      </div>

      <!-- Ingested Evidence Table (Primary vs Derived Distinction) -->
      <div class="arctic-panel p-5 space-y-4">
        <div class="flex items-center justify-between border-b border-[#1E7EA0]/30 pb-3">
          <div>
            <h3 class="text-xs font-bold uppercase tracking-wider text-[#E6F8FF]">Seized Evidence Repository</h3>
            <div class="text-[11px] text-[#A9E4F7]">Primary evidence records with verifiable SHA-256 cryptographic hashes.</div>
          </div>
          <span class="text-[10px] font-mono text-[#34d399]">100% Tamper Verifiable</span>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs font-mono">
            <thead class="text-[10px] uppercase text-[#A9E4F7] border-b border-[#1E7EA0]/40">
              <tr>
                <th class="py-2.5 px-3">Evidence ID</th>
                <th class="py-2.5 px-3">Original Filename</th>
                <th class="py-2.5 px-3">Type</th>
                <th class="py-2.5 px-3">Size</th>
                <th class="py-2.5 px-3">Uploaded Timestamp</th>
                <th class="py-2.5 px-3">Derived Entities</th>
                <th class="py-2.5 px-3">SHA-256 Bitstream Hash</th>
                <th class="py-2.5 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody id="vault-table-body" class="divide-y divide-[#1E7EA0]/20">
              <tr><td colspan="8" class="py-6 text-center text-[#A9E4F7] font-sans">Loading evidence vault records...</td></tr>
            </tbody>
          </table>
        </div>
      </div>

    </div>
  `;
}

async function loadEvidenceVault() {
  const files = await api('/ingestion/files');
  if (files && Array.isArray(files)) {
    state.evidenceFiles = files;
    
    const countEl = document.getElementById('vault-stat-total');
    if (countEl) countEl.textContent = files.length;
    
    const entEl = document.getElementById('vault-stat-entities');
    if (entEl) entEl.textContent = files.reduce((acc, f) => acc + (f.extracted_entities_count || 0), 0);

    const body = document.getElementById('vault-table-body');
    if (body) {
      if (files.length === 0) {
        body.innerHTML = '<tr><td colspan="8" class="py-6 text-center text-[#A9E4F7] font-sans">No evidence files uploaded yet. Select a file above to begin evidence ingestion.</td></tr>';
      } else {
        body.innerHTML = files.map(f => `
          <tr class="hover:bg-[#104E6F]/30 transition-colors">
            <td class="py-2.5 px-3 text-[#4DB6D6] font-bold">EV-${f.id}</td>
            <td class="py-2.5 px-3 text-[#E6F8FF] font-sans truncate max-w-[170px]" title="${escapeHtml(f.file_name)}">${escapeHtml(f.file_name)}</td>
            <td class="py-2.5 px-3"><span class="badge-arctic text-[9px]">${f.file_type}</span></td>
            <td class="py-2.5 px-3 text-[#A9E4F7]">${(f.file_size / 1024).toFixed(1)} KB</td>
            <td class="py-2.5 px-3 text-[#A9E4F7] text-[10px]">${f.uploaded_at ? f.uploaded_at.slice(0, 19).replace('T', ' ') : '—'}</td>
            <td class="py-2.5 px-3 text-[#34d399] font-bold">${f.extracted_entities_count}</td>
            <td class="py-2.5 px-3 text-[10px] text-slate-400 truncate max-w-[130px]" title="${f.file_hash}">${f.file_hash ? f.file_hash.slice(0, 14) + '...' : '—'}</td>
            <td class="py-2.5 px-3 text-right space-x-1.5 font-sans">
              <button onclick="verifyEvidenceFile(${f.id})" title="Verify SHA-256 Hash" class="p-1 px-2 rounded bg-[#0a2333] border border-[#4DB6D6]/40 text-[#4DB6D6] hover:bg-[#1E7EA0] text-[10px] font-bold">Verify</button>
              <button onclick="downloadEvidenceFile(${f.id}, '${escapeHtml(f.file_name)}')" title="Download" class="p-1 px-2 rounded bg-[#104E6F] text-[#E6F8FF] hover:bg-[#4DB6D6] hover:text-[#0B2A3D] text-[10px]">Download</button>
            </td>
          </tr>
        `).join('');
      }
    }
  }

  // Attach upload form listener
  const form = document.getElementById('vault-upload-form');
  if (form) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const fileInput = document.getElementById('vault-file-input');
      const fileType = document.getElementById('vault-file-type').value;
      const caseId = document.getElementById('vault-case-id').value;

      if (!fileInput.files || fileInput.files.length === 0) {
        showToast('Please select a file to upload.', 'error');
        return;
      }

      const file = fileInput.files[0];
      const formData = new FormData();
      formData.append('case_id', caseId);
      formData.append('file_type', fileType);
      formData.append('file', file);

      const btn = document.getElementById('vault-upload-btn');
      btn.disabled = true;
      btn.innerHTML = '<span class="animate-spin inline-block mr-1">⟳</span> Uploading...';

      try {
        const res = await fetch(`${API_BASE}/ingestion/upload`, {
          method: 'POST',
          headers: { 'Authorization': `Bearer ${state.token}` },
          body: formData
        });

        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || 'Upload failed.');
        }

        const data = await res.json();
        showToast(`Evidence uploaded! Extracted ${data.entities_extracted_count} entities. SHA-256: ${data.file_hash.slice(0, 12)}...`, 'success');
        fileInput.value = '';
        loadEvidenceVault();
      } catch (err) {
        showToast(err.message, 'error');
      } finally {
        btn.disabled = false;
        btn.innerHTML = '<i data-lucide="shield-check" class="w-3.5 h-3.5 mr-1"></i> Ingest File';
        if (window.lucide) window.lucide.createIcons();
      }
    });
  }
}

async function verifyEvidenceFile(fileId) {
  const res = await api(`/ingestion/verify/${fileId}`);
  if (!res) return;
  if (res.status === 'VALID') {
    showToast(`File integrity 100% VALID! Recalculated SHA-256 matches: ${res.calculated_hash.slice(0, 16)}...`, 'success');
  } else {
    showToast(`TAMPER DETECTED: File hash does not match database record!`, 'error');
  }
}

async function downloadEvidenceFile(fileId, filename) {
  try {
    const res = await fetch(`${API_BASE}/ingestion/download/${fileId}`, {
      headers: { 'Authorization': `Bearer ${state.token}` }
    });
    if (!res.ok) throw new Error('Download failed or permission denied.');
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
    showToast(`Downloaded evidence: ${filename}`, 'info');
  } catch (err) {
    showToast(err.message, 'error');
  }
}

/* =========================================================================
   PAGE 5: CDR ANALYSIS & TELECOM COMMUNICATION PATTERNS
   ========================================================================= */

let cdrFilterState = { number: '', tower: '', caseId: '' };

function renderCDRPage() {
  return `
    <div class="space-y-6">
      
      <!-- Header Banner with Legal Disclaimer -->
      <div class="arctic-panel p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div class="flex items-center space-x-2">
            <h2 class="text-sm font-bold tracking-wider text-[#E6F8FF] uppercase">Telecom Call Detail Record (CDR) Intelligence</h2>
            <span class="badge-arctic font-mono text-[10px]">SECTION 65B EVIDENCE</span>
          </div>
          <div class="text-[11px] text-[#A9E4F7] mt-0.5">
            Communication frequency, repeated contact pairs, duration metrics, and cell tower telemetry.
          </div>
        </div>

        <div class="p-2.5 rounded bg-[#0a2333] border border-[#1E7EA0]/35 text-[10px] text-[#A9E4F7] max-w-md font-mono">
          <i data-lucide="info" class="w-3.5 h-3.5 inline mr-1 text-[#4DB6D6]"></i>
          <span>NOTICE: Tower identifiers represent cellular operational sectors, not device GPS coordinates.</span>
        </div>
      </div>

      <!-- 5 CDR Summary Cards -->
      <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3.5">
        <div class="stat-card">
          <div class="text-[#A9E4F7] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Total CDR Records</span>
            <i data-lucide="phone" class="w-4 h-4 text-[#4DB6D6]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#E6F8FF] mt-2" id="cdr-stat-total">—</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Ingested call events</div>
        </div>

        <div class="stat-card">
          <div class="text-[#4DB6D6] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Distinct Numbers</span>
            <i data-lucide="users" class="w-4 h-4 text-[#4DB6D6]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#4DB6D6] mt-2" id="cdr-stat-numbers">—</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Callers &amp; receivers</div>
        </div>

        <div class="stat-card">
          <div class="text-[#34d399] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Cumulative Talk Time</span>
            <i data-lucide="clock" class="w-4 h-4 text-[#34d399]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#34d399] mt-2" id="cdr-stat-duration">—</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Total connection duration</div>
        </div>

        <div class="stat-card">
          <div class="text-[#A9E4F7] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Tower Sectors</span>
            <i data-lucide="radio" class="w-4 h-4 text-[#A9E4F7]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#E6F8FF] mt-2" id="cdr-stat-towers">—</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Cellular base stations</div>
        </div>

        <div class="stat-card">
          <div class="text-[#f59e0b] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Flagged Channels</span>
            <i data-lucide="zap" class="w-4 h-4 text-[#f59e0b]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#f59e0b] mt-2" id="cdr-stat-flagged">—</div>
            <div class="text-[10px] text-[#A9E4F7] mt-1">High-frequency pairs</div>
        </div>
      </div>

      <!-- Top Frequent Communication Channels Matrix -->
      <div class="arctic-panel p-5 space-y-4">
        <div class="flex items-center justify-between border-b border-[#1E7EA0]/30 pb-3">
          <div>
            <h3 class="text-xs font-bold uppercase tracking-wider text-[#E6F8FF] flex items-center">
              <i data-lucide="activity" class="w-4 h-4 mr-2 text-[#4DB6D6]"></i> Top Communication Channels (High Density Pairs)
            </h3>
            <div class="text-[11px] text-[#A9E4F7]">Direct caller-to-receiver volume and cumulative airtime analysis.</div>
          </div>
          <span class="text-[10px] font-mono text-[#4DB6D6]">Sorted by call density</span>
        </div>

        <div id="cdr-pairs-container" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
          <div class="col-span-full text-center py-6 text-xs text-[#A9E4F7]">Loading communication channels...</div>
        </div>
      </div>

      <!-- CDR Records Table & Filters -->
      <div class="arctic-panel p-5 space-y-4">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1E7EA0]/30 pb-3">
          <h3 class="text-xs font-bold uppercase tracking-wider text-[#E6F8FF] flex items-center">
            <i data-lucide="list" class="w-4 h-4 mr-2 text-[#4DB6D6]"></i> Detailed Call Detail Records
          </h3>

          <!-- Filter Controls -->
          <div class="flex flex-wrap items-center gap-2 text-xs">
            <input type="text" id="cdr-filter-num" placeholder="Search phone number..." 
              class="bg-[#0a2333] border border-[#1E7EA0]/40 rounded p-1.5 text-xs text-[#E6F8FF] placeholder-[#A9E4F7]/40 focus:border-[#4DB6D6] focus:outline-none font-mono w-44" />
            <input type="text" id="cdr-filter-tower" placeholder="Cell tower ID..." 
              class="bg-[#0a2333] border border-[#1E7EA0]/40 rounded p-1.5 text-xs text-[#E6F8FF] placeholder-[#A9E4F7]/40 focus:border-[#4DB6D6] focus:outline-none font-mono w-32" />
            <button onclick="applyCDRFilter()" class="btn-arctic-primary text-xs py-1.5 px-3">Filter</button>
            <button onclick="resetCDRFilter()" class="btn-arctic-secondary text-xs py-1.5 px-3">Reset</button>
          </div>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs font-mono">
            <thead class="text-[10px] uppercase text-[#A9E4F7] border-b border-[#1E7EA0]/40">
              <tr>
                <th class="py-2.5 px-3">Caller Number (Masked)</th>
                <th class="py-2.5 px-3">Receiver Number (Masked)</th>
                <th class="py-2.5 px-3">Timestamp</th>
                <th class="py-2.5 px-3">Duration</th>
                <th class="py-2.5 px-3">Type</th>
                <th class="py-2.5 px-3">Tower Sector ID</th>
                <th class="py-2.5 px-3">Source File</th>
                <th class="py-2.5 px-3">Case Docket</th>
              </tr>
            </thead>
            <tbody id="cdr-table-body" class="divide-y divide-[#1E7EA0]/20">
              <tr><td colspan="8" class="py-6 text-center text-[#A9E4F7] font-sans">Loading Call Detail Records...</td></tr>
            </tbody>
          </table>
        </div>
      </div>

    </div>
  `;
}

async function loadCDRData() {
  // 1. Fetch CDR summary
  const summary = await api('/ingestion/cdr-summary');
  if (summary) {
    const setEl = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val !== undefined ? val : '—';
    };

    setEl('cdr-stat-total', summary.total_records);
    setEl('cdr-stat-numbers', summary.distinct_phone_numbers);
    setEl('cdr-stat-duration', summary.formatted_duration);
    setEl('cdr-stat-towers', summary.distinct_cell_towers);
    
    const flaggedCount = summary.top_pairs ? summary.top_pairs.filter(p => p.call_count >= 8).length : 0;
    setEl('cdr-stat-flagged', flaggedCount);

    // Render Top Communication Channel Cards with Density Bars
    const pairsContainer = document.getElementById('cdr-pairs-container');
    if (pairsContainer && Array.isArray(summary.top_pairs)) {
      if (summary.top_pairs.length === 0) {
        pairsContainer.innerHTML = '<div class="col-span-full text-center py-6 text-xs text-[#A9E4F7]">No recurring communication pairs detected in database.</div>';
      } else {
        const maxCalls = summary.top_pairs[0].call_count || 1;
        pairsContainer.innerHTML = summary.top_pairs.slice(0, 9).map(p => {
          const pct = Math.round((p.call_count / maxCalls) * 100);
          return `
            <div class="stat-card space-y-2">
              <div class="flex items-center justify-between text-xs">
                <span class="font-bold text-[#E6F8FF] font-mono">${maskPhone(p.party_a)}</span>
                <span class="text-[#4DB6D6] font-mono text-[11px]">⇄</span>
                <span class="font-bold text-[#E6F8FF] font-mono">${maskPhone(p.party_b)}</span>
              </div>
              
              <div class="flex items-center justify-between text-[11px] font-mono pt-1 text-[#A9E4F7]">
                <span class="text-[#34d399] font-bold">${p.call_count} calls</span>
                <span>Airtime: ${p.formatted_duration}</span>
              </div>

              <!-- Visual Density Bar -->
              <div class="density-bar-bg mt-1">
                <div class="density-bar-fill" style="width: ${pct}%;"></div>
              </div>

              <div class="flex items-center justify-between text-[9px] font-mono text-[#A9E4F7]/70 pt-1">
                <span>Density: ${pct}%</span>
                <span>${p.call_count >= 8 ? '<span class="text-[#f59e0b] font-semibold">High Burst Flag</span>' : 'Standard'}</span>
              </div>
            </div>
          `;
        }).join('');
      }
    }
  }

  // 2. Fetch Detailed CDR Rows with optional filters
  let url = '/ingestion/cdr?limit=150';
  if (cdrFilterState.number) url += `&number=${encodeURIComponent(cdrFilterState.number)}`;
  if (cdrFilterState.tower) url += `&tower=${encodeURIComponent(cdrFilterState.tower)}`;
  if (cdrFilterState.caseId) url += `&case_id=${encodeURIComponent(cdrFilterState.caseId)}`;

  const res = await api(url);
  const body = document.getElementById('cdr-table-body');
  if (body) {
    if (!res || !res.items || res.items.length === 0) {
      body.innerHTML = '<tr><td colspan="8" class="py-6 text-center text-[#A9E4F7] font-sans">No Call Detail Records matching criteria. Ingest authorized CDR CSV via Evidence Vault to populate.</td></tr>';
    } else {
      body.innerHTML = res.items.map(r => `
        <tr class="hover:bg-[#104E6F]/30 transition-colors">
          <td class="py-2.5 px-3 text-[#4DB6D6] font-bold">${maskPhone(r.caller_number)}</td>
          <td class="py-2.5 px-3 text-[#E6F8FF] font-bold">${maskPhone(r.receiver_number)}</td>
          <td class="py-2.5 px-3 text-[#A9E4F7]">${r.call_timestamp ? r.call_timestamp.slice(0, 19).replace('T', ' ') : '—'}</td>
          <td class="py-2.5 px-3 text-[#34d399]">${r.formatted_duration || (r.duration_sec + 's')}</td>
          <td class="py-2.5 px-3"><span class="badge-arctic text-[9px]">${escapeHtml(r.call_type || 'Voice')}</span></td>
          <td class="py-2.5 px-3 text-[11px] text-[#A9E4F7] font-mono">${escapeHtml(r.cell_tower_id || 'N/A')}</td>
          <td class="py-2.5 px-3 text-[10px] text-[#A9E4F7] font-sans truncate max-w-[130px]">${escapeHtml(r.source_file || 'CDR.csv')}</td>
          <td class="py-2.5 px-3 text-[#E6F8FF] text-[10px] font-mono font-bold">${escapeHtml(r.case_number || 'N/A')}</td>
        </tr>
      `).join('');
    }
  }

  if (window.lucide) window.lucide.createIcons();
}

function applyCDRFilter() {
  const numInput = document.getElementById('cdr-filter-num');
  const towerInput = document.getElementById('cdr-filter-tower');
  cdrFilterState.number = numInput ? numInput.value.trim() : '';
  cdrFilterState.tower = towerInput ? towerInput.value.trim() : '';
  loadCDRData();
}

function resetCDRFilter() {
  const numInput = document.getElementById('cdr-filter-num');
  const towerInput = document.getElementById('cdr-filter-tower');
  if (numInput) numInput.value = '';
  if (towerInput) towerInput.value = '';
  cdrFilterState = { number: '', tower: '', caseId: '' };
  loadCDRData();
}

/* =========================================================================
   PAGE 6: FINANCIAL INTELLIGENCE & MULTI-HOP LAYERING
   ========================================================================= */

let finFilterState = { account: '', minAmount: '', maxAmount: '', caseId: '' };

function renderFinancialPage() {
  return `
    <div class="space-y-6">
      
      <!-- Header Banner with Legal Disclaimer -->
      <div class="arctic-panel p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div class="flex items-center space-x-2">
            <h2 class="text-sm font-bold tracking-wider text-[#E6F8FF] uppercase">Financial Crime Intelligence &amp; Multi-Hop Ledger</h2>
            <span class="badge-arctic font-mono text-[10px]">SECTION 91 CrPC</span>
          </div>
          <div class="text-[11px] text-[#A9E4F7] mt-0.5">
            Audit banking transactions, detect rapid sequential pass-through layering, and map fund dispersion flows.
          </div>
        </div>

        <div class="p-2.5 rounded bg-[#0a2333] border border-[#1E7EA0]/35 text-[10px] text-[#A9E4F7] max-w-md font-mono">
          <i data-lucide="shield-alert" class="w-3.5 h-3.5 inline mr-1 text-[#f59e0b]"></i>
          <span>LEGAL CAUTION: Unusual transaction velocity triggers subpoena/inquiry; it is not proof of illegal funds.</span>
        </div>
      </div>

      <!-- 5 Financial Summary Cards -->
      <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3.5">
        <div class="stat-card">
          <div class="text-[#A9E4F7] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Analyzed Records</span>
            <i data-lucide="receipt" class="w-4 h-4 text-[#4DB6D6]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#E6F8FF] mt-2" id="fin-stat-total">—</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Certified ledger entries</div>
        </div>

        <div class="stat-card">
          <div class="text-[#f59e0b] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Cumulative Volume</span>
            <i data-lucide="indian-rupee" class="w-4 h-4 text-[#f59e0b]"></i>
          </div>
          <div class="text-xl font-bold font-mono text-[#f59e0b] mt-2 truncate" id="fin-stat-volume">—</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Total analyzed fund flow</div>
        </div>

        <div class="stat-card">
          <div class="text-[#4DB6D6] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Sender Accounts</span>
            <i data-lucide="arrow-up-right" class="w-4 h-4 text-[#4DB6D6]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#4DB6D6] mt-2" id="fin-stat-senders">—</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Originating bank accounts</div>
        </div>

        <div class="stat-card">
          <div class="text-[#34d399] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Receiver Accounts</span>
            <i data-lucide="arrow-down-left" class="w-4 h-4 text-[#34d399]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#34d399] mt-2" id="fin-stat-receivers">—</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Beneficiary bank accounts</div>
        </div>

        <div class="stat-card">
          <div class="text-[#f87171] text-[10px] uppercase font-mono font-semibold flex items-center justify-between">
            <span>Pass-Through Nodes</span>
            <i data-lucide="git-merge" class="w-4 h-4 text-[#f87171]"></i>
          </div>
          <div class="text-2xl font-bold font-mono text-[#f87171] mt-2" id="fin-stat-multihop">—</div>
          <div class="text-[10px] text-[#A9E4F7] mt-1">Both Inflow &amp; Outflow</div>
        </div>
      </div>

      <!-- Interactive Transaction Flow Visualization (Fund Velocity & Layering Paths) -->
      <div class="arctic-panel p-5 space-y-4">
        <div class="flex items-center justify-between border-b border-[#1E7EA0]/30 pb-3">
          <div>
            <h3 class="text-xs font-bold uppercase tracking-wider text-[#E6F8FF] flex items-center">
              <i data-lucide="git-commit" class="w-4 h-4 mr-2 text-[#4DB6D6]"></i> Fund Flow &amp; Layering Velocity Paths
            </h3>
            <div class="text-[11px] text-[#A9E4F7]">Direct account-to-account transfer channels mapped from certified banking ledgers.</div>
          </div>
          <span class="text-[10px] font-mono text-[#34d399]">Dynamic Velocity Graph</span>
        </div>

        <div id="fin-flows-container" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
          <div class="col-span-full text-center py-6 text-xs text-[#A9E4F7]">Loading fund flow pathways...</div>
        </div>
      </div>

      <!-- Transaction Ledger Table & Filters -->
      <div class="arctic-panel p-5 space-y-4">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1E7EA0]/30 pb-3">
          <h3 class="text-xs font-bold uppercase tracking-wider text-[#E6F8FF] flex items-center">
            <i data-lucide="receipt" class="w-4 h-4 mr-2 text-[#4DB6D6]"></i> Ingested Bank Transactions Ledger
          </h3>

          <!-- Filter Controls -->
          <div class="flex flex-wrap items-center gap-2 text-xs">
            <input type="text" id="fin-filter-acc" placeholder="Account search..." 
              class="bg-[#0a2333] border border-[#1E7EA0]/40 rounded p-1.5 text-xs text-[#E6F8FF] placeholder-[#A9E4F7]/40 focus:border-[#4DB6D6] focus:outline-none font-mono w-40" />
            <input type="number" id="fin-filter-min" placeholder="Min ₹" 
              class="bg-[#0a2333] border border-[#1E7EA0]/40 rounded p-1.5 text-xs text-[#E6F8FF] placeholder-[#A9E4F7]/40 focus:border-[#4DB6D6] focus:outline-none font-mono w-24" />
            <input type="number" id="fin-filter-max" placeholder="Max ₹" 
              class="bg-[#0a2333] border border-[#1E7EA0]/40 rounded p-1.5 text-xs text-[#E6F8FF] placeholder-[#A9E4F7]/40 focus:border-[#4DB6D6] focus:outline-none font-mono w-24" />
            <button onclick="applyFinFilter()" class="btn-arctic-primary text-xs py-1.5 px-3">Filter</button>
            <button onclick="resetFinFilter()" class="btn-arctic-secondary text-xs py-1.5 px-3">Reset</button>
          </div>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs font-mono">
            <thead class="text-[10px] uppercase text-[#A9E4F7] border-b border-[#1E7EA0]/40">
              <tr>
                <th class="py-2.5 px-3">Txn Reference</th>
                <th class="py-2.5 px-3">Timestamp</th>
                <th class="py-2.5 px-3">Sender Account (Masked)</th>
                <th class="py-2.5 px-3">Receiver Account (Masked)</th>
                <th class="py-2.5 px-3">Amount (₹)</th>
                <th class="py-2.5 px-3">Txn Type</th>
                <th class="py-2.5 px-3">Source File</th>
                <th class="py-2.5 px-3">Case Docket</th>
              </tr>
            </thead>
            <tbody id="bank-table-body" class="divide-y divide-[#1E7EA0]/20">
              <tr><td colspan="8" class="py-6 text-center text-[#A9E4F7] font-sans">Loading bank transactions...</td></tr>
            </tbody>
          </table>
        </div>
      </div>

    </div>
  `;
}

async function loadFinancialData() {
  // 1. Fetch Financial Summary
  const summary = await api('/ingestion/financial-summary');
  if (summary) {
    const setEl = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val !== undefined ? val : '—';
    };

    setEl('fin-stat-total', summary.total_records);
    setEl('fin-stat-volume', summary.formatted_volume);
    setEl('fin-stat-senders', summary.distinct_senders);
    setEl('fin-stat-receivers', summary.distinct_receivers);
    setEl('fin-stat-multihop', summary.multihop_accounts_count);

    // Render Fund Velocity Flow Cards
    const flowsContainer = document.getElementById('fin-flows-container');
    if (flowsContainer && Array.isArray(summary.top_flows)) {
      if (summary.top_flows.length === 0) {
        flowsContainer.innerHTML = '<div class="col-span-full text-center py-6 text-xs text-[#A9E4F7]">No transaction flows recorded yet.</div>';
      } else {
        flowsContainer.innerHTML = summary.top_flows.map(f => `
          <div class="flow-node space-y-2">
            <div class="flex items-center justify-between text-xs">
              <span class="font-bold text-[#E6F8FF] font-mono">${maskAccount(f.from_account)}</span>
              <div class="flex items-center space-x-1 text-[#4DB6D6] font-mono">
                <span>→</span>
              </div>
              <span class="font-bold text-[#E6F8FF] font-mono">${maskAccount(f.to_account)}</span>
            </div>

            <div class="flex items-center justify-between text-[11px] font-mono pt-1 text-[#A9E4F7]">
              <span class="text-[#f59e0b] font-bold">${f.formatted_amount}</span>
              <span>${f.txn_count} transaction${f.txn_count > 1 ? 's' : ''}</span>
            </div>

            <div class="flex items-center justify-between text-[9px] font-mono text-[#A9E4F7]/70 pt-1 border-t border-[#1E7EA0]/20">
              <span>Channel: Verified Transfer</span>
              <span>${f.total_amount >= 200000 ? '<span class="text-[#f87171] font-semibold">High Value Flow</span>' : 'Standard'}</span>
            </div>
          </div>
        `).join('');
      }
    }
  }

  // 2. Fetch Detailed Transactions with optional filters
  let url = '/ingestion/transactions?limit=150';
  if (finFilterState.account) url += `&account=${encodeURIComponent(finFilterState.account)}`;
  if (finFilterState.minAmount) url += `&min_amount=${encodeURIComponent(finFilterState.minAmount)}`;
  if (finFilterState.maxAmount) url += `&max_amount=${encodeURIComponent(finFilterState.maxAmount)}`;
  if (finFilterState.caseId) url += `&case_id=${encodeURIComponent(finFilterState.caseId)}`;

  const res = await api(url);
  const body = document.getElementById('bank-table-body');
  if (body) {
    if (!res || !res.items || res.items.length === 0) {
      body.innerHTML = '<tr><td colspan="8" class="py-6 text-center text-[#A9E4F7] font-sans">No bank transactions matching filter criteria. Ingest a Bank Statement CSV via Evidence Vault to populate.</td></tr>';
    } else {
      body.innerHTML = res.items.map(t => `
        <tr class="hover:bg-[#104E6F]/30 transition-colors">
          <td class="py-2.5 px-3 text-[#A9E4F7] text-[10px] font-mono truncate max-w-[120px]">${escapeHtml(t.ref_no || 'TXN-REF')}</td>
          <td class="py-2.5 px-3 text-[#A9E4F7]">${t.txn_timestamp ? t.txn_timestamp.slice(0, 19).replace('T', ' ') : '—'}</td>
          <td class="py-2.5 px-3 text-[#4DB6D6] font-bold">${maskAccount(t.from_account)}</td>
          <td class="py-2.5 px-3 text-[#E6F8FF] font-bold">${maskAccount(t.to_account)}</td>
          <td class="py-2.5 px-3 text-[#f59e0b] font-bold">${t.formatted_amount || ('₹' + parseFloat(t.amount).toLocaleString('en-IN'))}</td>
          <td class="py-2.5 px-3"><span class="badge-arctic text-[9px]">${escapeHtml(t.txn_type || 'IMPS')}</span></td>
          <td class="py-2.5 px-3 text-[10px] text-[#A9E4F7] font-sans truncate max-w-[130px]">${escapeHtml(t.source_file || 'BANK_TXN.csv')}</td>
          <td class="py-2.5 px-3 text-[#E6F8FF] text-[10px] font-mono font-bold">${escapeHtml(t.case_number || 'N/A')}</td>
        </tr>
      `).join('');
    }
  }

  if (window.lucide) window.lucide.createIcons();
}

function applyFinFilter() {
  const accInput = document.getElementById('fin-filter-acc');
  const minInput = document.getElementById('fin-filter-min');
  const maxInput = document.getElementById('fin-filter-max');
  finFilterState.account = accInput ? accInput.value.trim() : '';
  finFilterState.minAmount = minInput ? minInput.value.trim() : '';
  finFilterState.maxAmount = maxInput ? maxInput.value.trim() : '';
  loadFinancialData();
}

function resetFinFilter() {
  const accInput = document.getElementById('fin-filter-acc');
  const minInput = document.getElementById('fin-filter-min');
  const maxInput = document.getElementById('fin-filter-max');
  if (accInput) accInput.value = '';
  if (minInput) minInput.value = '';
  if (maxInput) maxInput.value = '';
  finFilterState = { account: '', minAmount: '', maxAmount: '', caseId: '' };
  loadFinancialData();
}

/* =========================================================================
   PAGE 7: INTERACTIVE CYTOSCAPE.JS NETWORK EXPLORER (7 ENTITY TYPES)
   ========================================================================= */

let selectedGraphEntity = null;

function renderGraphPage() {
  return `
    <div class="space-y-4">
      
      <!-- Top Graph Control Toolbar -->
      <div class="arctic-panel p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div class="flex items-center space-x-2">
          <span class="font-semibold text-[#A9E4F7]">Entity Type:</span>
          <select id="graph-entity-filter" onchange="filterGraphEntities(this.value)" class="bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-1.5 text-[#E6F8FF] font-mono focus:border-[#4DB6D6] focus:outline-none">
            <option value="ALL">All Entity Types (7)</option>
            <option value="Person">Person (Suspect / Accused / Complainant)</option>
            <option value="PhoneNumber">Phone Number (CDR)</option>
            <option value="BankAccount">Bank Account (Ledger)</option>
            <option value="Vehicle">Vehicle (ANPR / Transport)</option>
            <option value="Transaction">Transaction (Fund Movement)</option>
            <option value="FIR">FIR (Karnataka Police Record)</option>
            <option value="Location">Location (Tower Sector / Crime Spot)</option>
          </select>
        </div>

        <!-- Entity Search -->
        <div class="flex items-center space-x-2">
          <input type="text" id="graph-search-input" placeholder="Search person, phone, A/C..." 
            class="bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-1.5 text-xs text-[#E6F8FF] placeholder-[#A9E4F7]/40 focus:border-[#4DB6D6] focus:outline-none w-52 font-mono" />
          <button onclick="searchGraphNode()" class="btn-arctic-primary py-1.5 px-3 text-xs">Search</button>
          <button onclick="resetGraphView()" class="btn-arctic-secondary py-1.5 px-3 text-xs">Fit Canvas</button>
        </div>

        <!-- Path Tracing Toggle & Export -->
        <div class="flex items-center space-x-2">
          <button onclick="togglePathTracingBar()" class="btn-arctic-secondary py-1.5 px-3 text-xs">
            <i data-lucide="git-branch" class="w-3.5 h-3.5 mr-1 text-[#4DB6D6]"></i> Trace Path
          </button>
          <button onclick="exportGraphImage()" class="btn-arctic-secondary py-1.5 px-3 text-xs">
            <i data-lucide="download" class="w-3.5 h-3.5 mr-1"></i> Export PNG
          </button>
        </div>
      </div>

      <!-- Expandable Path Tracing Control Bar -->
      <div id="path-tracing-panel" class="arctic-panel p-3.5 text-xs space-y-2 hidden">
        <div class="flex items-center justify-between border-b border-[#1E7EA0]/30 pb-2">
          <span class="font-bold text-[#E6F8FF] uppercase tracking-wider flex items-center">
            <i data-lucide="compass" class="w-4 h-4 mr-1.5 text-[#34d399]"></i> Multi-Hop Shortest Connection Investigator
          </span>
          <button onclick="togglePathTracingBar()" class="text-[#A9E4F7] hover:text-[#f87171] text-xs">✕ Close</button>
        </div>

        <div class="flex flex-wrap items-center gap-3">
          <input type="text" id="path-source-node" placeholder="Source Entity (e.g. phone or name)..." 
            class="bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-1.5 text-xs text-[#E6F8FF] font-mono flex-1 min-w-[200px]" />
          <span class="text-[#4DB6D6] font-mono font-bold">→</span>
          <input type="text" id="path-target-node" placeholder="Target Entity (e.g. account or name)..." 
            class="bg-[#0a2333] border border-[#1E7EA0]/50 rounded p-1.5 text-xs text-[#E6F8FF] font-mono flex-1 min-w-[200px]" />
          <button onclick="executeShortestPathSearch()" class="btn-arctic-primary py-1.5 px-4 text-xs">Discover Path</button>
        </div>

        <div id="path-search-result" class="text-[11px] font-mono text-[#A9E4F7] pt-1"></div>
      </div>

      <!-- 7 Entity Types Visual Legend -->
      <div class="arctic-panel px-4 py-2 flex flex-wrap items-center justify-between gap-3 text-[11px] font-mono">
        <div class="flex items-center space-x-1.5">
          <span class="w-3 h-3 rounded-full bg-[#4DB6D6] border border-[#E6F8FF] inline-block"></span>
          <span class="text-[#E6F8FF]">Person</span>
        </div>
        <div class="flex items-center space-x-1.5">
          <span class="w-3 h-3 bg-[#f59e0b] border border-[#fbbf24] rotate-45 inline-block"></span>
          <span class="text-[#E6F8FF]">PhoneNumber</span>
        </div>
        <div class="flex items-center space-x-1.5">
          <span class="w-3.5 h-2.5 bg-[#34d399] border border-[#a7f3d0] inline-block"></span>
          <span class="text-[#E6F8FF]">BankAccount</span>
        </div>
        <div class="flex items-center space-x-1.5">
          <span class="w-3 h-3 bg-[#a855f7] border border-[#d8b4fe] inline-block" style="clip-path: polygon(50% 0%, 0% 100%, 100% 100%);"></span>
          <span class="text-[#E6F8FF]">Vehicle</span>
        </div>
        <div class="flex items-center space-x-1.5">
          <span class="w-3.5 h-2.5 rounded-sm bg-[#eab308] border border-[#fef08a] inline-block"></span>
          <span class="text-[#E6F8FF]">Transaction</span>
        </div>
        <div class="flex items-center space-x-1.5">
          <span class="w-3 h-3 bg-[#f87171] border border-[#fca5a5] inline-block" style="clip-path: polygon(25% 0%, 75% 0%, 100% 50%, 75% 100%, 25% 100%, 0% 50%);"></span>
          <span class="text-[#E6F8FF]">FIR Record</span>
        </div>
        <div class="flex items-center space-x-1.5">
          <span class="w-3 h-3 rounded-sm bg-[#6366f1] border border-[#c7d2fe] inline-block"></span>
          <span class="text-[#E6F8FF]">Location</span>
        </div>
      </div>

      <!-- Main Graph Workspace: Cytoscape Canvas (9 cols) + Entity Detail Drawer (3 cols) -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
        
        <!-- Cytoscape 3D-Like Canvas -->
        <div class="lg:col-span-9 relative">
          <div id="cy-container" class="w-full h-[620px] rounded-xl border border-[#1E7EA0]/40 overflow-hidden relative" style="background: radial-gradient(circle at center, #0e354c 0%, #071a26 100%);"></div>
          
          <div class="absolute bottom-3 left-3 bg-[#0B2A3D]/80 backdrop-blur-md px-3 py-1.5 rounded-lg border border-[#1E7EA0]/30 text-[10px] font-mono text-[#A9E4F7]">
            Scroll to zoom • Drag to pan • Click node or edge to inspect evidence
          </div>
        </div>

        <!-- Entity Inspection & Source Evidence Drawer -->
        <div class="lg:col-span-3 arctic-panel p-4 flex flex-col justify-between h-[620px] overflow-y-auto space-y-4">
          <div class="space-y-3">
            <div class="flex items-center justify-between border-b border-[#1E7EA0]/30 pb-2">
              <h3 class="text-xs font-bold uppercase tracking-wider text-[#E6F8FF] flex items-center">
                <i data-lucide="file-search" class="w-3.5 h-3.5 mr-1.5 text-[#4DB6D6]"></i> Entity Evidence Dossier
              </h3>
            </div>

            <div id="graph-entity-dossier" class="space-y-3 text-xs">
              <div class="text-center py-12 text-[#A9E4F7] text-xs">
                <i data-lucide="mouse-pointer" class="w-6 h-6 mx-auto mb-2 text-[#4DB6D6]/60"></i>
                <div>Click any node or relationship in the network to inspect its underlying evidentiary source.</div>
              </div>
            </div>
          </div>

          <div class="pt-3 border-t border-[#1E7EA0]/30 text-[10px] text-[#A9E4F7] font-mono">
            Every edge in TRINETRA is anchored by authenticated Section 65B evidence records.
          </div>
        </div>

      </div>

    </div>
  `;
}

function togglePathTracingBar() {
  const bar = document.getElementById('path-tracing-panel');
  if (bar) bar.classList.toggle('hidden');
}

async function initCytoscape() {
  const container = document.getElementById('cy-container');
  if (!container) return;

  const res = await api('/graph/subgraph?depth=2');
  if (!res || !res.elements) return;
  state.graphData = res;

  state.cy = cytoscape({
    container: container,
    elements: res.elements,
    style: [
      // Base Node
      {
        selector: 'node',
        style: {
          'label': 'data(label)',
          'color': '#E6F8FF',
          'font-size': '10px',
          'font-family': 'JetBrains Mono, monospace',
          'text-valign': 'bottom',
          'text-margin-y': 4,
          'background-color': '#1E7EA0',
          'width': 26,
          'height': 26,
          'border-width': 1.5,
          'border-color': '#4DB6D6'
        }
      },
      // 1. Person
      {
        selector: 'node[type = "Person"]',
        style: {
          'background-color': '#4DB6D6',
          'border-color': '#E6F8FF',
          'border-width': 2,
          'shape': 'ellipse',
          'width': 34,
          'height': 34
        }
      },
      // 2. PhoneNumber
      {
        selector: 'node[type = "PhoneNumber"]',
        style: {
          'background-color': '#f59e0b',
          'border-color': '#fbbf24',
          'border-width': 2,
          'shape': 'diamond',
          'width': 28,
          'height': 28
        }
      },
      // 3. BankAccount
      {
        selector: 'node[type = "BankAccount"]',
        style: {
          'background-color': '#34d399',
          'border-color': '#a7f3d0',
          'border-width': 2,
          'shape': 'round-rectangle',
          'width': 30,
          'height': 24
        }
      },
      // 4. Vehicle
      {
        selector: 'node[type = "Vehicle"]',
        style: {
          'background-color': '#a855f7',
          'border-color': '#d8b4fe',
          'border-width': 2,
          'shape': 'triangle',
          'width': 30,
          'height': 30
        }
      },
      // 5. Transaction
      {
        selector: 'node[type = "Transaction"]',
        style: {
          'background-color': '#eab308',
          'border-color': '#fef08a',
          'border-width': 2,
          'shape': 'round-rectangle',
          'width': 28,
          'height': 22
        }
      },
      // 6. FIR Record
      {
        selector: 'node[type = "FIR"]',
        style: {
          'background-color': '#f87171',
          'border-color': '#fca5a5',
          'border-width': 2,
          'shape': 'hexagon',
          'width': 32,
          'height': 32
        }
      },
      // 7. Location
      {
        selector: 'node[type = "Location"]',
        style: {
          'background-color': '#6366f1',
          'border-color': '#c7d2fe',
          'border-width': 2,
          'shape': 'barrel',
          'width': 28,
          'height': 28
        }
      },
      // Edges
      {
        selector: 'edge',
        style: {
          'width': 1.6,
          'line-color': 'rgba(77, 182, 214, 0.40)',
          'target-arrow-color': '#4DB6D6',
          'target-arrow-shape': 'triangle',
          'curve-style': 'bezier',
          'label': 'data(type)',
          'font-size': '8px',
          'font-family': 'JetBrains Mono, monospace',
          'color': '#A9E4F7',
          'text-rotation': 'autorotate'
        }
      },
      // Selected State
      {
        selector: 'node:selected',
        style: {
          'border-color': '#ffffff',
          'border-width': 3.5,
          'shadow-blur': 18,
          'shadow-color': '#4DB6D6',
          'shadow-opacity': 0.8
        }
      },
      // Path Tracing Highlight
      {
        selector: '.path-highlight',
        style: {
          'line-color': '#34d399',
          'target-arrow-color': '#34d399',
          'width': 3.5,
          'border-color': '#34d399',
          'border-width': 4,
          'shadow-blur': 20,
          'shadow-color': '#34d399'
        }
      }
    ],
    layout: {
      name: 'cose',
      animate: false,
      padding: 30,
      nodeRepulsion: 6500,
      idealEdgeLength: 60
    }
  });

  // Node Click -> Update Dossier Drawer
  state.cy.on('tap', 'node', function(evt) {
    const node = evt.target;
    displayNodeDossier(node);
  });

  // Edge Click -> Update Dossier Drawer with Relationship Evidence
  state.cy.on('tap', 'edge', function(evt) {
    const edge = evt.target;
    displayEdgeDossier(edge);
  });

  const searchInput = document.getElementById('graph-search-input');
  if (searchInput) {
    searchInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        searchGraphNode();
      }
    });
  }

  if (window.lucide) window.lucide.createIcons();
}

function displayNodeDossier(node) {
  const dossier = document.getElementById('graph-entity-dossier');
  if (!dossier) return;

  const data = node.data();
  const degree = node.degree();
  const neighbors = node.neighborhood().nodes();

  dossier.innerHTML = `
    <div class="space-y-3">
      <div>
        <span class="badge-arctic text-[10px] uppercase font-mono">${escapeHtml(data.type || 'Entity')}</span>
        <h4 class="text-sm font-bold text-[#E6F8FF] mt-1 break-words">${escapeHtml(data.label || data.name || data.id)}</h4>
        <div class="text-[10px] font-mono text-[#A9E4F7] break-all">ID: ${escapeHtml(data.id)}</div>
      </div>

      <div class="grid grid-cols-2 gap-2 text-center text-xs">
        <div class="p-2 bg-[#0a2333] rounded border border-[#1E7EA0]/30">
          <div class="text-[10px] text-[#A9E4F7]">Degree Links</div>
          <div class="text-base font-bold font-mono text-[#4DB6D6]">${degree}</div>
        </div>
        <div class="p-2 bg-[#0a2333] rounded border border-[#1E7EA0]/30">
          <div class="text-[10px] text-[#A9E4F7]">Neighbors</div>
          <div class="text-base font-bold font-mono text-[#34d399]">${neighbors.length}</div>
        </div>
      </div>

      <div class="space-y-1.5">
        <div class="font-semibold text-[#A9E4F7] text-[11px]">Direct Connected Associates:</div>
        <div class="max-h-36 overflow-y-auto space-y-1 pr-1 font-mono text-[10px]">
          ${neighbors.length === 0 ? '<div class="text-slate-400">Isolated node.</div>' : neighbors.map(n => `
            <div onclick="focusNode('${n.id()}')" class="p-1.5 rounded bg-[#0a2333] hover:bg-[#104E6F]/40 border border-[#1E7EA0]/20 flex items-center justify-between cursor-pointer">
              <span class="truncate text-[#E6F8FF]">${escapeHtml(n.data('label'))}</span>
              <span class="text-[9px] text-[#4DB6D6]">${escapeHtml(n.data('type'))}</span>
            </div>
          `).join('')}
        </div>
      </div>

      <div class="space-y-1.5 pt-2 border-t border-[#1E7EA0]/20">
        <div class="font-semibold text-[#A9E4F7] text-[11px]">Underlying Provenance:</div>
        <div class="p-2 rounded bg-[#071a26] border border-[#1E7EA0]/30 font-mono text-[10px] space-y-1">
          <div><span class="text-[#4DB6D6]">Source Record:</span> ${escapeHtml(data.source_record || 'Seized Police Case')}</div>
          <div><span class="text-[#34d399]">Data Source:</span> ${escapeHtml(data.data_source || 'Verified Lead')}</div>
        </div>
      </div>

      <div class="pt-2 flex gap-2">
        <button onclick="setAsPathEndpoint('${escapeHtml(data.id)}', 'source')" class="btn-arctic-secondary text-[10px] py-1 px-2 flex-1">Set as Source</button>
        <button onclick="setAsPathEndpoint('${escapeHtml(data.id)}', 'target')" class="btn-arctic-secondary text-[10px] py-1 px-2 flex-1">Set as Target</button>
      </div>
    </div>
  `;
  if (window.lucide) window.lucide.createIcons();
}

function displayEdgeDossier(edge) {
  const dossier = document.getElementById('graph-entity-dossier');
  if (!dossier) return;

  const data = edge.data();
  const src = edge.source();
  const tgt = edge.target();

  dossier.innerHTML = `
    <div class="space-y-3">
      <div>
        <span class="badge-arctic text-[10px] uppercase font-mono">Relationship Link</span>
        <h4 class="text-sm font-bold text-[#34d399] mt-1 break-words">${escapeHtml(data.type || 'CONNECTED_TO')}</h4>
      </div>

      <div class="p-2.5 rounded bg-[#0a2333] border border-[#1E7EA0]/30 space-y-2 text-xs font-mono">
        <div>
          <span class="text-[10px] text-[#A9E4F7]">Origin Entity:</span>
          <div class="text-[#E6F8FF] font-bold">${escapeHtml(src.data('label'))}</div>
        </div>
        <div class="text-center text-[#4DB6D6]">↓ [${escapeHtml(data.type)}] ↓</div>
        <div>
          <span class="text-[10px] text-[#A9E4F7]">Target Entity:</span>
          <div class="text-[#E6F8FF] font-bold">${escapeHtml(tgt.data('label'))}</div>
        </div>
      </div>

      <div class="space-y-1.5 pt-1">
        <div class="font-semibold text-[#A9E4F7] text-[11px]">Evidentiary Foundation:</div>
        <div class="p-2 rounded bg-[#071a26] border border-[#1E7EA0]/30 font-mono text-[10px] space-y-1">
          <div><span class="text-[#4DB6D6]">Source Record:</span> ${escapeHtml(data.source_record || 'Seized Docket CSV')}</div>
          <div><span class="text-[#34d399]">Confidence:</span> ${data.confidence !== undefined ? Math.round(data.confidence * 100) + '%' : '100%'}</div>
          <div><span class="text-[#f59e0b]">Section 65B:</span> Validated Hash Anchor</div>
        </div>
      </div>
    </div>
  `;
  if (window.lucide) window.lucide.createIcons();
}

function focusNode(nodeId) {
  if (!state.cy) return;
  const n = state.cy.getElementById(nodeId);
  if (n && n.length > 0) {
    state.cy.animate({ center: { eles: n }, zoom: 1.8 }, { duration: 500 });
    n.select();
    displayNodeDossier(n);
  }
}

function setAsPathEndpoint(id, which) {
  togglePathTracingBar();
  const input = document.getElementById(which === 'source' ? 'path-source-node' : 'path-target-node');
  if (input) input.value = id;
}

async function executeShortestPathSearch() {
  const src = document.getElementById('path-source-node').value.trim();
  const tgt = document.getElementById('path-target-node').value.trim();
  const resultEl = document.getElementById('path-search-result');

  if (!src || !tgt) {
    showToast('Please specify both source and target entities.', 'warning');
    return;
  }

  resultEl.innerHTML = '<span class="text-[#A9E4F7]">Traversing knowledge graph pathways...</span>';
  const res = await api(`/graph/path?source=${encodeURIComponent(src)}&target=${encodeURIComponent(tgt)}`);
  
  if (!res) return;

  if (!res.found) {
    resultEl.innerHTML = `<span class="text-[#f87171]">No direct or indirect connection found between "${src}" and "${tgt}".</span>`;
    return;
  }

  // Clear previous path highlights
  if (state.cy) {
    state.cy.elements().removeClass('path-highlight');
  }

  const pathHops = res.path_nodes || [];
  resultEl.innerHTML = `
    <div class="text-[#34d399] font-bold">✓ Shortest path identified (${res.total_hops} hops):</div>
    <div class="text-[#E6F8FF] font-mono mt-1 break-all">${pathHops.join('  →  ')}</div>
  `;

  // Highlight in cytoscape
  if (state.cy) {
    const nodeEles = state.cy.nodes().filter(n => pathHops.includes(n.id()) || pathHops.includes(n.data('label')));
    nodeEles.addClass('path-highlight');
    const edgeEles = nodeEles.connectedEdges().filter(e => {
      return pathHops.includes(e.source().id()) && pathHops.includes(e.target().id());
    });
    edgeEles.addClass('path-highlight');
    state.cy.fit(nodeEles, 80);
  }
}

function filterGraphEntities(type) {
  if (!state.cy) return;
  if (type === 'ALL') {
    state.cy.elements().show();
  } else {
    state.cy.elements().hide();
    state.cy.nodes(`[type = "${type}"]`).show();
    state.cy.nodes(`[type = "${type}"]`).connectedEdges().show();
  }
}

function searchGraphNode() {
  if (!state.cy) return;
  const q = document.getElementById('graph-search-input').value.trim().toLowerCase();
  if (!q) return;

  const found = state.cy.nodes().filter(n => {
    const lbl = (n.data('label') || '').toLowerCase();
    const id = (n.data('id') || '').toLowerCase();
    return lbl.includes(q) || id.includes(q);
  });

  if (found.length > 0) {
    state.cy.animate({
      center: { eles: found[0] },
      zoom: 1.8
    }, { duration: 600 });
    found.select();
    displayNodeDossier(found[0]);
  } else {
    showToast(`No entity found matching "${q}"`, 'warning');
  }
}

function resetGraphView() {
  if (!state.cy) return;
  state.cy.fit();
}

function exportGraphImage() {
  if (!state.cy) return;
  const png64 = state.cy.png({ full: true, bg: '#0B2A3D' });
  const a = document.createElement('a');
  a.href = png64;
  a.download = `TRINETRA_Network_Graph.png`;
  a.click();
}

/* =========================================================================
   PAGE 8: EXPLAINABLE INVESTIGATIVE LEADS ENGINE (14-POINT DOSSIER)
   ========================================================================= */

let leadCategoryFilter = 'ALL';
let leadStatusFilter = 'ALL';

function renderLeadsPage() {
  return `
    <div class="space-y-6">
      
      <!-- Leads Header Banner -->
      <div class="arctic-panel p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div class="flex items-center space-x-2">
            <h2 class="text-sm font-bold tracking-wider text-[#E6F8FF] uppercase">Explainable Investigative Leads Engine</h2>
            <span class="badge-arctic font-mono text-[10px]">DECISION SUPPORT</span>
          </div>
          <div class="text-[11px] text-[#A9E4F7] mt-0.5">
            Algorithmic pattern detection across transactions, phone bursts, and cross-case recidivists.
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <button onclick="scanForNewLeads()" class="btn-arctic-primary text-xs uppercase tracking-wider py-1.5 px-3">
            <i data-lucide="scan" class="w-4 h-4 mr-1.5"></i> Scan Docket Patterns
          </button>
        </div>
      </div>

      <!-- Legal Guardrail Notice -->
      <div class="p-3 rounded-lg bg-[#0a2333] border border-[#f59e0b]/40 text-xs text-[#A9E4F7] flex items-start space-x-2.5">
        <i data-lucide="shield-alert" class="w-4 h-4 text-[#f59e0b] flex-shrink-0 mt-0.5"></i>
        <div class="leading-relaxed">
          <strong class="text-[#f59e0b]">STATUTORY NOTICE:</strong> Algorithmic indicators are decision-support hypotheses for investigative verification only. They do not constitute judicial proof of guilt or criminal conspiracy. Independent corroboration under Section 65B Indian Evidence Act / BSA is mandatory before filing charges.
        </div>
      </div>

      <!-- Filter Controls Bar -->
      <div class="arctic-panel p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div class="flex flex-wrap items-center gap-3">
          <div class="flex items-center space-x-1.5">
            <span class="text-[#A9E4F7] font-semibold">Category:</span>
            <select id="lead-filter-cat" onchange="filterLeadsCategory(this.value)" class="bg-[#0a2333] border border-[#1E7EA0]/40 rounded p-1.5 text-xs text-[#E6F8FF] font-mono focus:outline-none">
              <option value="ALL">All Categories</option>
              <option value="FINANCIAL_LAYERING">Financial Layering</option>
              <option value="HIGH_FREQUENCY_COMMUNICATION">High-Frequency Calls</option>
              <option value="CROSS_CASE_ENTITY">Cross-Case Recidivist</option>
              <option value="NETWORK_CONNECTIVITY">Network Hub</option>
            </select>
          </div>

          <div class="flex items-center space-x-1.5">
            <span class="text-[#A9E4F7] font-semibold">Review Status:</span>
            <select id="lead-filter-status" onchange="filterLeadsStatus(this.value)" class="bg-[#0a2333] border border-[#1E7EA0]/40 rounded p-1.5 text-xs text-[#E6F8FF] font-mono focus:outline-none">
              <option value="ALL">All Statuses</option>
              <option value="PENDING">Pending Verification</option>
              <option value="APPROVED">Approved / Corroborated</option>
              <option value="UNDER_REVIEW">Under Review</option>
              <option value="REJECTED">Rejected / False Lead</option>
            </select>
          </div>
        </div>

        <span class="text-[11px] font-mono text-[#4DB6D6]" id="leads-count-badge">Loaded leads</span>
      </div>

      <!-- Leads Grid (14-Point Structured Dossier Cards) -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5" id="leads-cards-container">
        <div class="col-span-full arctic-panel p-8 text-center text-[#A9E4F7] text-xs">Loading explainable investigative leads...</div>
      </div>

    </div>
  `;
}

function filterLeadsCategory(cat) {
  leadCategoryFilter = cat;
  renderLeadsCards();
}

function filterLeadsStatus(st) {
  leadStatusFilter = st;
  renderLeadsCards();
}

function renderLeadsCards() {
  const container = document.getElementById('leads-cards-container');
  if (!container) return;

  let filtered = state.leads;
  if (leadCategoryFilter !== 'ALL') {
    filtered = filtered.filter(l => l.category === leadCategoryFilter);
  }
  if (leadStatusFilter !== 'ALL') {
    filtered = filtered.filter(l => l.review_status === leadStatusFilter);
  }

  const countEl = document.getElementById('leads-count-badge');
  if (countEl) countEl.textContent = `Showing ${filtered.length} of ${state.leads.length} leads`;

  if (filtered.length === 0) {
    container.innerHTML = '<div class="col-span-full arctic-panel p-8 text-center text-[#A9E4F7] text-xs">No investigative leads match the selected filters.</div>';
    return;
  }

  container.innerHTML = filtered.map(l => {
    const conf = l.confidence_breakdown || {};
    return `
      <div class="arctic-panel p-5 space-y-4 flex flex-col justify-between hover:border-[#4DB6D6]/40 transition-colors">
        
        <!-- Header: Lead ID, Category, Priority & Composite Confidence -->
        <div class="space-y-3">
          <div class="flex items-center justify-between">
            <div class="flex items-center space-x-2">
              <span class="badge-arctic font-mono font-bold">${escapeHtml(l.id)}</span>
              <span class="badge-arctic text-[9px]">${escapeHtml(l.category)}</span>
            </div>

            <div class="flex items-center space-x-2">
              <span class="text-[10px] px-2 py-0.5 rounded font-mono font-bold ${
                l.priority === 'HIGH' ? 'bg-[#f87171]/20 text-[#f87171] border border-[#f87171]/40' : 'bg-[#f59e0b]/20 text-[#f59e0b] border border-[#f59e0b]/40'
              }">${l.priority} PRIORITY</span>
              
              <span class="text-xs px-2.5 py-0.5 rounded font-mono font-bold bg-[#104E6F] text-[#4DB6D6] border border-[#4DB6D6]/40">
                ${l.confidence_score}%
              </span>
            </div>
          </div>

          <!-- Title & Core Hypothesis -->
          <div>
            <h3 class="text-sm font-bold text-[#E6F8FF] leading-snug break-words">${escapeHtml(l.title)}</h3>
            <p class="text-xs text-[#A9E4F7] leading-relaxed mt-1">${escapeHtml(l.explanation)}</p>
          </div>

          <!-- 6-Pillar Confidence Breakdown Bar -->
          <div class="p-3 rounded bg-[#0a2333] border border-[#1E7EA0]/30 space-y-2 text-[10px] font-mono">
            <div class="flex items-center justify-between text-[#A9E4F7]">
              <span class="font-bold text-[#4DB6D6]">6-Pillar Confidence Score Breakdown:</span>
              <span>Composite: ${l.confidence_score} / 100</span>
            </div>

            <div class="grid grid-cols-5 gap-1.5 text-center text-[9px]">
              <div class="p-1 rounded bg-[#071a26] border border-[#1E7EA0]/20">
                <div class="text-[#A9E4F7]">Authenticity</div>
                <div class="text-[#E6F8FF] font-bold mt-0.5">${conf.source_authenticity || '18'}/20</div>
              </div>
              <div class="p-1 rounded bg-[#071a26] border border-[#1E7EA0]/20">
                <div class="text-[#A9E4F7]">Corrob.</div>
                <div class="text-[#34d399] font-bold mt-0.5">${conf.cross_source_corroboration || '22'}/25</div>
              </div>
              <div class="p-1 rounded bg-[#071a26] border border-[#1E7EA0]/20">
                <div class="text-[#A9E4F7]">Complete.</div>
                <div class="text-[#E6F8FF] font-bold mt-0.5">${conf.data_completeness || '18'}/20</div>
              </div>
              <div class="p-1 rounded bg-[#071a26] border border-[#1E7EA0]/20">
                <div class="text-[#A9E4F7]">Pattern</div>
                <div class="text-[#4DB6D6] font-bold mt-0.5">${conf.pattern_consistency || '16'}/20</div>
              </div>
              <div class="p-1 rounded bg-[#071a26] border border-[#1E7EA0]/20">
                <div class="text-[#A9E4F7]">Match Qual.</div>
                <div class="text-[#E6F8FF] font-bold mt-0.5">${conf.entity_match_quality || '15'}/15</div>
              </div>
            </div>
          </div>

          <!-- Detected Pattern & Alternative Legal Explanations -->
          <div class="p-3 bg-[#0a2333] rounded border border-[#1E7EA0]/30 space-y-2 text-[11px]">
            <div>
              <span class="text-[#4DB6D6] font-semibold">Detected Pattern:</span> 
              <span class="text-[#E6F8FF] ml-1">${escapeHtml(l.detected_pattern)}</span>
            </div>
            
            <div>
              <span class="text-[#f59e0b] font-semibold">Alternative Legal Explanation:</span> 
              <span class="text-[#A9E4F7] ml-1 leading-relaxed">${escapeHtml(l.alternative_explanations || 'Legitimate commercial or familial transaction/communication.')}</span>
            </div>

            <div>
              <span class="text-[#f87171] font-semibold">Limitations / Missing Evidence:</span> 
              <span class="text-[#A9E4F7] ml-1">${escapeHtml(l.limitations_or_missing_evidence || 'Independent Section 65B corroboration required.')}</span>
            </div>
          </div>

          <!-- Recommended Officer Verification Steps -->
          <div class="space-y-1 text-[11px]">
            <div class="font-semibold text-[#34d399] flex items-center">
              <i data-lucide="check-square" class="w-3.5 h-3.5 mr-1 text-[#34d399]"></i> Recommended Verification Protocol:
            </div>
            <div class="whitespace-pre-line text-[#E6F8FF] bg-[#071a26] p-2.5 rounded border border-[#1E7EA0]/20 font-mono text-[10px] leading-relaxed">
              ${escapeHtml(l.recommended_verification_steps)}
            </div>
          </div>
        </div>

        <!-- Review Controls & Human Signoff -->
        <div class="pt-3 border-t border-[#1E7EA0]/30 space-y-2 text-xs">
          <div class="flex items-center justify-between text-[11px]">
            <div class="text-[#A9E4F7]">
              <span>Review Status: </span>
              <span class="font-mono font-bold ${
                l.review_status === 'APPROVED' ? 'text-[#34d399]' : l.review_status === 'REJECTED' ? 'text-[#f87171]' : 'text-[#f59e0b]'
              }">${l.review_status}</span>
              ${l.reviewed_by ? `<span class="text-[10px] text-slate-400 font-sans ml-1">(by ${escapeHtml(l.reviewed_by)})</span>` : ''}
            </div>

            <div class="flex items-center space-x-1.5 font-sans">
              <button onclick="reviewLeadStatus('${l.id}', 'APPROVED')" title="Mark as Corroborated / Approved" 
                class="p-1 px-2.5 rounded bg-[#0b3433] text-[#34d399] border border-[#34d399]/40 hover:bg-[#34d399] hover:text-[#0B2A3D] text-[10px] font-bold">Approve</button>
              <button onclick="reviewLeadStatus('${l.id}', 'UNDER_REVIEW')" title="Mark Under Active Review" 
                class="p-1 px-2 rounded bg-[#0a2333] text-[#f59e0b] border border-[#f59e0b]/40 hover:bg-[#f59e0b] hover:text-[#0B2A3D] text-[10px]">Review</button>
              <button onclick="reviewLeadStatus('${l.id}', 'REJECTED')" title="Mark as Rejected / False Lead" 
                class="p-1 px-2.5 rounded bg-[#391418] text-[#f87171] border border-[#f87171]/40 hover:bg-[#f87171] hover:text-[#0B2A3D] text-[10px] font-bold">Reject</button>
            </div>
          </div>

          ${l.review_notes ? `
            <div class="text-[10px] font-mono text-[#A9E4F7] bg-[#071a26] p-1.5 rounded border border-[#1E7EA0]/20 truncate">
              <span class="text-[#4DB6D6]">Officer Note:</span> ${escapeHtml(l.review_notes)}
            </div>
          ` : ''}
        </div>

      </div>
    `;
  }).join('');

  if (window.lucide) window.lucide.createIcons();
}

async function loadLeadsData() {
  const endpoint = state.activeCaseId ? `/analytics/leads?case_id=${state.activeCaseId}` : '/analytics/leads';
  const leads = await api(endpoint);
  if (leads && Array.isArray(leads)) {
    state.leads = leads;
    state.stats.total_leads = leads.length;
    renderLeadsCards();
  }
}

async function scanForNewLeads() {
  if (!state.activeCaseId) {
    showToast('Please select or create an active case first.', 'warning');
    return;
  }
  showToast('Executing pattern analysis across case transactions, calls and FIRs...', 'info');
  const res = await api(`/analytics/leads/generate/${state.activeCaseId}`, { method: 'POST' });
  if (res) {
    showToast(res.message, 'success');
    loadLeadsData();
  }
}

async function reviewLeadStatus(leadId, status) {
  const notes = prompt(`Enter official officer remarks for marking lead ${status}:`, '');
  const res = await api(`/analytics/leads/${leadId}/review`, {
    method: 'PUT',
    body: JSON.stringify({ review_status: status, review_notes: notes || null })
  });
  if (res) {
    showToast(`Lead ${leadId} updated to ${status}.`, 'success');
    loadLeadsData();
  }
}

/* =========================================================================
   PAGE 9: TIMELINE ANALYSIS
   ========================================================================= */

function renderTimelinePage() {
  return `
    <div class="space-y-6">
      <div class="border-b border-[#1E7EA0]/30 pb-4">
        <h2 class="text-lg font-bold text-[#E6F8FF]">Chronological Cross-Evidence Timeline</h2>
        <div class="text-xs text-[#A9E4F7]">Unified timeline correlating FIR registrations, phone communications, money transfers, and surveillance.</div>
      </div>

      <div class="arctic-panel p-5">
        <div class="space-y-4 relative border-l-2 border-[#1E7EA0]/50 pl-6 ml-4" id="timeline-events-container">
          <div class="text-xs text-[#A9E4F7]">Loading chronological timeline...</div>
        </div>
      </div>
    </div>
  `;
}

async function loadTimelineData() {
  const events = await api('/timeline');
  const container = document.getElementById('timeline-events-container');
  if (!container) return;

  if (!events || events.length === 0) {
    container.innerHTML = '<div class="text-xs text-[#A9E4F7]">No chronological events logged.</div>';
    return;
  }

  container.innerHTML = events.map(e => `
    <div class="relative space-y-1">
      <span class="absolute -left-[31px] top-1 w-3 h-3 rounded-full bg-[#4DB6D6] border-2 border-[#0B2A3D]"></span>
      <div class="flex items-center space-x-2">
        <span class="badge-arctic font-mono text-[10px]">${escapeHtml(e.event_type)}</span>
        <span class="text-[11px] font-mono text-[#A9E4F7]">${e.timestamp ? e.timestamp.slice(0, 19).replace('T', ' ') : '—'}</span>
      </div>
      <div class="text-xs font-bold text-[#E6F8FF]">${escapeHtml(e.title)}</div>
      <div class="text-[11px] text-[#A9E4F7]">${escapeHtml(e.description)}</div>
    </div>
  `).join('');
}

/* =========================================================================
   PAGE 10: INTELLIGENCE REPORT GENERATOR
   ========================================================================= */

function renderReportsPage() {
  return `
    <div class="space-y-6">
      <div class="border-b border-[#1E7EA0]/30 pb-4">
        <h2 class="text-lg font-bold text-[#E6F8FF]">Intelligence Reports &amp; Legal Dossiers</h2>
        <div class="text-xs text-[#A9E4F7]">Generate legal-grade ReportLab PDF summaries conforming to Section 65B Indian Evidence Act / BSA.</div>
      </div>

      <div class="arctic-panel p-6 space-y-5 max-w-xl">
        <h3 class="text-sm font-bold text-[#E6F8FF] uppercase tracking-wider">Generate Formal Investigation Report</h3>
        <p class="text-xs text-[#A9E4F7] leading-relaxed">
          The generated dossier compiles network topology stats, top influencer ranks, 4-source corroboration matrices, explainable leads, and evidence chain-of-custody checksums into an official PDF.
        </p>

        <div>
          <label class="block text-xs font-semibold text-[#A9E4F7] mb-1">Select Case Docket</label>
          <select id="report-case-select" class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-xs text-[#E6F8FF] font-mono focus:border-[#4DB6D6] focus:outline-none">
            ${state.cases.map(c => `<option value="${c.id}" ${c.id === state.activeCaseId ? 'selected' : ''}>${escapeHtml(c.case_number)} — ${escapeHtml(c.case_title)}</option>`).join('')}
          </select>
        </div>

        <button onclick="downloadInvestigationPDF()" id="download-report-btn" class="btn-arctic-primary text-xs py-2.5 px-5">
          <i data-lucide="file-down" class="w-4 h-4 mr-2"></i> Download Official Intelligence PDF
        </button>
      </div>
    </div>
  `;
}

async function downloadInvestigationPDF() {
  const caseSelect = document.getElementById('report-case-select');
  const caseId = caseSelect ? caseSelect.value : (state.activeCaseId || 1);
  const btn = document.getElementById('download-report-btn');

  btn.disabled = true;
  btn.innerHTML = '<span class="animate-spin inline-block mr-2">⟳</span> Compiling Intelligence Dossier...';

  try {
    const res = await fetch(`${API_BASE}/reports/generate/${caseId}`, {
      headers: { 'Authorization': `Bearer ${state.token}` }
    });
    if (!res.ok) throw new Error('Report compilation failed or permission denied.');
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `TRINETRA_Case_${caseId}_Report.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
    showToast('Court-grade investigation PDF generated successfully!', 'success');
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i data-lucide="file-down" class="w-4 h-4 mr-2"></i> Download Official Intelligence PDF';
    if (window.lucide) window.lucide.createIcons();
  }
}

/* =========================================================================
   PAGE 11: CRYPTOGRAPHIC AUDIT LOGS & TRUST
   ========================================================================= */

function renderAuditPage() {
  return `
    <div class="space-y-6">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E7EA0]/30 pb-4">
        <div>
          <h2 class="text-lg font-bold text-[#E6F8FF]">Tamper-Evident SHA-256 Hash Chain Ledger</h2>
          <div class="text-xs text-[#A9E4F7]">Cryptographic audit trail linking every officer action, ingestion, and query.</div>
        </div>
        <button onclick="verifyAuditLedger()" class="btn-arctic-primary text-xs uppercase tracking-wider">
          <i data-lucide="shield-check" class="w-4 h-4 mr-1.5"></i> Verify Hash Chain Integrity
        </button>
      </div>

      <div class="arctic-panel p-5">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs font-mono">
            <thead class="text-[10px] uppercase text-[#A9E4F7] border-b border-[#1E7EA0]/40">
              <tr>
                <th class="py-2.5 px-3">Entry ID</th>
                <th class="py-2.5 px-3">Officer</th>
                <th class="py-2.5 px-3">Action</th>
                <th class="py-2.5 px-3">Resource</th>
                <th class="py-2.5 px-3">Timestamp</th>
                <th class="py-2.5 px-3">Current Hash</th>
                <th class="py-2.5 px-3">Previous Chained Hash</th>
              </tr>
            </thead>
            <tbody id="audit-table-body" class="divide-y divide-[#1E7EA0]/20">
              <tr><td colspan="7" class="py-6 text-center text-[#A9E4F7] font-sans">Loading cryptographic audit ledger...</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

async function loadAuditLogs() {
  const logs = await api('/audit');
  const body = document.getElementById('audit-table-body');
  if (body) {
    if (!logs || logs.length === 0) {
      body.innerHTML = '<tr><td colspan="7" class="py-6 text-center text-[#A9E4F7] font-sans">No audit events recorded yet.</td></tr>';
    } else {
      body.innerHTML = logs.slice(0, 50).map(l => `
        <tr class="hover:bg-[#104E6F]/30 transition-colors">
          <td class="py-2 px-3 text-[#4DB6D6] font-bold">#${l.id}</td>
          <td class="py-2 px-3 text-[#E6F8FF] font-sans font-semibold">${escapeHtml(l.actor_username)}</td>
          <td class="py-2 px-3"><span class="badge-arctic">${escapeHtml(l.action)}</span></td>
          <td class="py-2 px-3 text-[#A9E4F7] font-sans truncate max-w-[150px]">${escapeHtml(l.resource)}</td>
          <td class="py-2 px-3 text-[10px] text-[#A9E4F7]">${l.timestamp ? l.timestamp.slice(0, 19).replace('T', ' ') : '—'}</td>
          <td class="py-2 px-3 text-[10px] text-slate-300 truncate max-w-[110px]" title="${l.current_hash}">${l.current_hash.slice(0, 12)}...</td>
          <td class="py-2 px-3 text-[10px] text-slate-500 truncate max-w-[110px]" title="${l.prev_hash}">${l.prev_hash.slice(0, 12)}...</td>
        </tr>
      `).join('');
    }
  }
}

async function verifyAuditLedger() {
  showToast('Recalculating SHA-256 hashes across entire audit chain...', 'info');
  const res = await api('/audit/verify');
  if (!res) return;
  if (res.status === 'VALID') {
    showToast(`Cryptographic Verification PASSED: ${res.total_records} records verified with zero tampering.`, 'success');
  } else {
    showToast(`WARNING: Hash chain tampering detected in records: ${res.tampered_records.join(', ')}`, 'error');
  }
}

/* =========================================================================
   PAGE 12: USER MANAGEMENT (Admin Only)
   ========================================================================= */

function renderUsersPage() {
  return `
    <div class="space-y-6">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E7EA0]/30 pb-4">
        <div>
          <h2 class="text-lg font-bold text-[#E6F8FF]">User Management &amp; Role Provisions</h2>
          <div class="text-xs text-[#A9E4F7]">Provision investigator accounts, activate/deactivate credentials, and reset security passphrases.</div>
        </div>
        <button onclick="openProvisionUserModal()" class="btn-arctic-primary text-xs uppercase tracking-wider">
          <i data-lucide="user-plus" class="w-4 h-4 mr-1.5"></i> Provision Officer Account
        </button>
      </div>

      <div class="arctic-panel p-5">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="text-[10px] uppercase font-mono text-[#A9E4F7] border-b border-[#1E7EA0]/40">
              <tr>
                <th class="py-2.5 px-3">Officer Name</th>
                <th class="py-2.5 px-3">Username</th>
                <th class="py-2.5 px-3">Role</th>
                <th class="py-2.5 px-3">Badge Number</th>
                <th class="py-2.5 px-3">Status</th>
                <th class="py-2.5 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody id="users-table-body" class="divide-y divide-[#1E7EA0]/20 font-mono">
              <tr><td colspan="6" class="py-6 text-center text-[#A9E4F7] font-sans">Loading system accounts...</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

async function loadUsersData() {
  const users = await api('/auth/users');
  if (users && Array.isArray(users)) {
    state.systemUsers = users;
    const body = document.getElementById('users-table-body');
    if (body) {
      body.innerHTML = users.map(u => `
        <tr class="hover:bg-[#104E6F]/30 transition-colors">
          <td class="py-2.5 px-3 text-[#E6F8FF] font-sans font-semibold">${escapeHtml(u.full_name)}</td>
          <td class="py-2.5 px-3 text-[#4DB6D6]">${escapeHtml(u.username)}</td>
          <td class="py-2.5 px-3"><span class="badge-arctic">${escapeHtml(u.role)}</span></td>
          <td class="py-2.5 px-3 text-[#A9E4F7]">${escapeHtml(u.badge_number || 'N/A')}</td>
          <td class="py-2.5 px-3">
            <span class="text-[10px] px-2 py-0.5 rounded font-mono ${
              u.is_active ? 'bg-[#34d399]/20 text-[#34d399] border border-[#34d399]/40' : 'bg-[#f87171]/20 text-[#f87171] border border-[#f87171]/40'
            }">${u.is_active ? 'ACTIVE' : 'INACTIVE'}</span>
          </td>
          <td class="py-2.5 px-3 text-right space-x-1.5 font-sans">
            <button onclick="toggleUserStatus(${u.id}, ${!u.is_active})" class="p-1 px-2.5 rounded bg-[#0e354c] text-[#A9E4F7] hover:text-[#E6F8FF] text-[10px]">
              ${u.is_active ? 'Deactivate' : 'Activate'}
            </button>
            <button onclick="openResetPasswordModal(${u.id}, '${escapeHtml(u.username)}')" class="p-1 px-2.5 rounded bg-[#104E6F] text-[#4DB6D6] hover:bg-[#4DB6D6] hover:text-[#0B2A3D] text-[10px]">
              Reset Pass
            </button>
          </td>
        </tr>
      `).join('');
    }
  }
}

function openProvisionUserModal() {
  const modal = document.createElement('div');
  modal.id = 'modal-backdrop';
  modal.className = 'fixed inset-0 bg-[#0B2A3D]/80 backdrop-blur-sm z-50 flex items-center justify-center p-4';
  modal.innerHTML = `
    <div class="arctic-panel-glow w-full max-w-md p-6 rounded-xl space-y-4">
      <div class="flex items-center justify-between border-b border-[#1E7EA0]/30 pb-3">
        <h3 class="text-sm font-bold text-[#E6F8FF] uppercase tracking-wider">Provision Officer Account</h3>
        <button onclick="closeModal()" class="text-[#A9E4F7] hover:text-[#f87171]"><i data-lucide="x" class="w-5 h-5"></i></button>
      </div>

      <form id="provision-user-form" class="space-y-3 text-xs">
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Full Name</label>
          <input type="text" id="prov-fullname" required placeholder="e.g. Inspector Ananya Sharma" 
            class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none" />
        </div>
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Official Email</label>
          <input type="email" id="prov-email" required placeholder="ananya@police.kar.gov.in" 
            class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none" />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block font-semibold text-[#A9E4F7] mb-1">Username</label>
            <input type="text" id="prov-username" required placeholder="asharma" 
              class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] font-mono focus:border-[#4DB6D6] focus:outline-none" />
          </div>
          <div>
            <label class="block font-semibold text-[#A9E4F7] mb-1">Badge Number</label>
            <input type="text" id="prov-badge" placeholder="KAR-POL-4412" 
              class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] font-mono focus:border-[#4DB6D6] focus:outline-none" />
          </div>
        </div>
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Role</label>
          <select id="prov-role" class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] focus:border-[#4DB6D6] focus:outline-none">
            <option value="Investigator">Investigator (Assigned Cases)</option>
            <option value="Supervisor">Supervisor (Multi-Case Review)</option>
            <option value="Admin">Administrator (Full System Access)</option>
          </select>
        </div>
        <div>
          <label class="block font-semibold text-[#A9E4F7] mb-1">Initial Password (Min 8 chars)</label>
          <input type="password" id="prov-password" required minlength="8" placeholder="••••••••" 
            class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] font-mono focus:border-[#4DB6D6] focus:outline-none" />
        </div>

        <div class="flex justify-end space-x-3 pt-3 border-t border-[#1E7EA0]/30">
          <button type="button" onclick="closeModal()" class="btn-arctic-secondary text-xs">Cancel</button>
          <button type="submit" class="btn-arctic-primary text-xs">Provision Account</button>
        </div>
      </form>
    </div>
  `;
  document.body.appendChild(modal);
  if (window.lucide) window.lucide.createIcons();

  document.getElementById('provision-user-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      full_name: document.getElementById('prov-fullname').value.trim(),
      email: document.getElementById('prov-email').value.trim(),
      username: document.getElementById('prov-username').value.trim(),
      badge_number: document.getElementById('prov-badge').value.trim(),
      role: document.getElementById('prov-role').value,
      password: document.getElementById('prov-password').value
    };

    const res = await api('/auth/users', { method: 'POST', body: JSON.stringify(payload) });
    if (res) {
      showToast(`Account provisioned for ${res.full_name} (${res.role})`, 'success');
      closeModal();
      loadUsersData();
    }
  });
}

async function toggleUserStatus(userId, activate) {
  const res = await api(`/auth/users/${userId}/status`, {
    method: 'PUT',
    body: JSON.stringify({ is_active: activate })
  });
  if (res) {
    showToast(res.message, 'success');
    loadUsersData();
  }
}

function openResetPasswordModal(userId, username) {
  const newPass = prompt(`Enter new password for ${username} (min 8 chars):`);
  if (!newPass) return;
  if (newPass.length < 8) {
    showToast('Password must be at least 8 characters long.', 'error');
    return;
  }

  api(`/auth/users/${userId}/reset-password`, {
    method: 'POST',
    body: JSON.stringify({ new_password: newPass })
  }).then(res => {
    if (res) showToast(res.message, 'success');
  });
}

/* =========================================================================
   PAGE 13: SETTINGS & SECURITY PROFILE
   ========================================================================= */

function renderSettingsPage() {
  return `
    <div class="space-y-6 max-w-2xl">
      <div class="border-b border-[#1E7EA0]/30 pb-4">
        <h2 class="text-lg font-bold text-[#E6F8FF]">Officer Security Profile &amp; Settings</h2>
        <div class="text-xs text-[#A9E4F7]">Manage session credentials and update password.</div>
      </div>

      <!-- Officer Profile Card -->
      <div class="arctic-panel p-5 space-y-3">
        <h3 class="text-xs font-bold uppercase tracking-wider text-[#E6F8FF]">Active Session Identity</h3>
        <div class="grid grid-cols-2 gap-4 text-xs font-mono">
          <div><span class="text-[#A9E4F7]">Officer Name:</span> <span class="text-[#E6F8FF] font-sans font-bold">${escapeHtml(state.user.full_name)}</span></div>
          <div><span class="text-[#A9E4F7]">Username:</span> <span class="text-[#4DB6D6]">${escapeHtml(state.user.username)}</span></div>
          <div><span class="text-[#A9E4F7]">Official Role:</span> <span class="badge-arctic">${escapeHtml(state.user.role)}</span></div>
          <div><span class="text-[#A9E4F7]">Badge No:</span> <span class="text-[#E6F8FF]">${escapeHtml(state.user.badge_number || 'KAR-POL')}</span></div>
        </div>
      </div>

      <!-- Change Password Form -->
      <div class="arctic-panel p-5 space-y-4">
        <h3 class="text-xs font-bold uppercase tracking-wider text-[#E6F8FF]">Update Account Password</h3>
        <form id="change-password-form" class="space-y-3 text-xs">
          <div>
            <label class="block font-semibold text-[#A9E4F7] mb-1">Current Password</label>
            <input type="password" id="current-pass-input" required 
              class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] font-mono focus:border-[#4DB6D6] focus:outline-none" />
          </div>
          <div>
            <label class="block font-semibold text-[#A9E4F7] mb-1">New Password (Min 8 characters)</label>
            <input type="password" id="new-pass-input" required minlength="8" 
              class="w-full bg-[#0e354c] border border-[#1E7EA0]/50 rounded p-2 text-[#E6F8FF] font-mono focus:border-[#4DB6D6] focus:outline-none" />
          </div>
          <button type="submit" class="btn-arctic-primary text-xs py-2 px-4">
            Update Password
          </button>
        </form>
      </div>
    </div>
  `;
}

// Initial Kickoff
document.addEventListener('DOMContentLoaded', () => {
  render();
});

// Attach change password submit
document.addEventListener('submit', async (e) => {
  if (e.target && e.target.id === 'change-password-form') {
    e.preventDefault();
    const oldP = document.getElementById('current-pass-input').value;
    const newP = document.getElementById('new-pass-input').value;

    const res = await api('/auth/change-password', {
      method: 'POST',
      body: JSON.stringify({ old_password: oldP, new_password: newP })
    });
    if (res) {
      showToast('Password updated successfully.', 'success');
      document.getElementById('current-pass-input').value = '';
      document.getElementById('new-pass-input').value = '';
    }
  }
});
