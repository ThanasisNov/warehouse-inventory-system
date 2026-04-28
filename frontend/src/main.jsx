import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
const API = API_BASE.endsWith("/api") ? API_BASE : `${API_BASE}/api`;
const transactionTypes = [
  "INITIAL_STOCK",
  "PURCHASE",
  "CHARGE",
  "RETURN",
  "WAREHOUSE_DESTRUCTION",
  "CREW_DESTRUCTION",
  "ADJUSTMENT_PLUS",
  "ADJUSTMENT_MINUS",
];
const crewTypes = new Set(["CHARGE", "RETURN", "CREW_DESTRUCTION"]);
const translations = {
  en: {
    appName: "Warehouse",
    language: "Language",
    saved: "Saved.",
    requestFailed: "Request failed",
    validationError: "Validation error",
    loading: "Loading...",
    loadError: "Could not load inventory data.",
    empty: "No records to show.",
    noLowStock: "No low-stock items.",
    noRecentTransactions: "No recent transactions.",
    noAssignedStock: "No assigned stock.",
    download: "Download",
    dashboard: "Dashboard",
    categories: "Categories",
    items: "Items",
    crews: "Crews",
    transactions: "Transactions",
    stock: "Stock",
    reports: "Reports",
    activeItems: "Active items",
    lowStockItems: "Low stock items",
    createTransaction: "Create transaction",
    lowStock: "Low Stock",
    recentTransactions: "Recent Transactions",
    categoryName: "Category name",
    crewName: "Crew name",
    create: "Create",
    name: "Name",
    status: "Status",
    active: "Active",
    inactive: "Inactive",
    markInactive: "Mark inactive",
    code: "Code",
    category: "Category",
    unit: "Unit",
    warehouse: "Warehouse",
    threshold: "Threshold",
    lowThreshold: "Low threshold",
    initialStock: "Initial stock",
    createItem: "Create item",
    assignedStock: "Assigned stock",
    none: "None",
    item: "Item",
    crew: "Crew",
    quantity: "Quantity",
    date: "Date",
    notes: "Notes",
    saveTransaction: "Save transaction",
    historyFilters: "History Filters",
    allItems: "All items",
    allCrews: "All crews",
    allTypes: "All types",
    warehouseStock: "Warehouse Stock",
    crewStock: "Crew Stock",
    exportWarehouseStock: "Export warehouse stock",
    exportCrewStock: "Export crew stock",
    exportTransactionHistory: "Export transaction history",
    type: "Type",
    transactionTypes: {
      INITIAL_STOCK: "Initial stock",
      PURCHASE: "Purchase",
      CHARGE: "Charge",
      RETURN: "Return",
      WAREHOUSE_DESTRUCTION: "Warehouse destruction",
      CREW_DESTRUCTION: "Crew destruction",
      ADJUSTMENT_PLUS: "Adjustment plus",
      ADJUSTMENT_MINUS: "Adjustment minus",
    },
  },
  el: {
    appName: "Αποθήκη",
    language: "Γλώσσα",
    saved: "Αποθηκεύτηκε.",
    requestFailed: "Το αίτημα απέτυχε",
    validationError: "Σφάλμα επικύρωσης",
    loading: "Φόρτωση...",
    loadError: "Δεν ήταν δυνατή η φόρτωση των δεδομένων αποθήκης.",
    empty: "Δεν υπάρχουν εγγραφές.",
    noLowStock: "Δεν υπάρχουν είδη με χαμηλό απόθεμα.",
    noRecentTransactions: "Δεν υπάρχουν πρόσφατες κινήσεις.",
    noAssignedStock: "Δεν υπάρχει χρεωμένο απόθεμα.",
    download: "Λήψη",
    dashboard: "Πίνακας ελέγχου",
    categories: "Κατηγορίες",
    items: "Είδη",
    crews: "Συνεργεία",
    transactions: "Κινήσεις",
    stock: "Απόθεμα",
    reports: "Αναφορές",
    activeItems: "Ενεργά είδη",
    lowStockItems: "Είδη με χαμηλό απόθεμα",
    createTransaction: "Νέα κίνηση",
    lowStock: "Χαμηλό Απόθεμα",
    recentTransactions: "Πρόσφατες Κινήσεις",
    categoryName: "Όνομα κατηγορίας",
    crewName: "Όνομα συνεργείου",
    create: "Δημιουργία",
    name: "Όνομα",
    status: "Κατάσταση",
    active: "Ενεργό",
    inactive: "Ανενεργό",
    markInactive: "Απενεργοποίηση",
    code: "Κωδικός",
    category: "Κατηγορία",
    unit: "Μονάδα",
    warehouse: "Αποθήκη",
    threshold: "Όριο",
    lowThreshold: "Όριο χαμηλού αποθέματος",
    initialStock: "Αρχικό απόθεμα",
    createItem: "Δημιουργία είδους",
    assignedStock: "Χρεωμένο απόθεμα",
    none: "Κανένα",
    item: "Είδος",
    crew: "Συνεργείο",
    quantity: "Ποσότητα",
    date: "Ημερομηνία",
    notes: "Σημειώσεις",
    saveTransaction: "Αποθήκευση κίνησης",
    historyFilters: "Φίλτρα ιστορικού",
    allItems: "Όλα τα είδη",
    allCrews: "Όλα τα συνεργεία",
    allTypes: "Όλοι οι τύποι",
    warehouseStock: "Απόθεμα Αποθήκης",
    crewStock: "Απόθεμα Συνεργείων",
    exportWarehouseStock: "Εξαγωγή αποθέματος αποθήκης",
    exportCrewStock: "Εξαγωγή αποθέματος συνεργείων",
    exportTransactionHistory: "Εξαγωγή ιστορικού κινήσεων",
    type: "Τύπος",
    transactionTypes: {
      INITIAL_STOCK: "Αρχικό απόθεμα",
      PURCHASE: "Αγορά",
      CHARGE: "Χρέωση",
      RETURN: "Επιστροφή",
      WAREHOUSE_DESTRUCTION: "Καταστροφή αποθήκης",
      CREW_DESTRUCTION: "Καταστροφή συνεργείου",
      ADJUSTMENT_PLUS: "Θετική διόρθωση",
      ADJUSTMENT_MINUS: "Αρνητική διόρθωση",
    },
  },
};

async function request(path, options) {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(apiErrorMessage(body.detail));
  }
  return res.json();
}

function apiErrorMessage(detail) {
  if (!detail) return "Request failed";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((entry) => {
        const location = Array.isArray(entry.loc) ? entry.loc.filter((part) => part !== "body").join(".") : "";
        return location ? `${location}: ${entry.msg}` : entry.msg;
      })
      .join("\n");
  }
  return JSON.stringify(detail);
}

function today() {
  return new Date().toISOString().slice(0, 10);
}

function formatQuantity(value) {
  const number = Number(value ?? 0);
  if (!Number.isFinite(number)) return value;
  return number.toLocaleString(undefined, {
    minimumFractionDigits: 3,
    maximumFractionDigits: 3,
  });
}

function App() {
  const [tab, setTab] = useState("dashboard");
  const [language, setLanguage] = useState(() => localStorage.getItem("language") || "en");
  const [data, setData] = useState({
    dashboard: null,
    categories: [],
    items: [],
    crews: [],
    transactions: [],
    warehouseStock: [],
    crewStock: [],
  });
  const [message, setMessage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const t = translations[language];

  function changeLanguage(value) {
    setLanguage(value);
    localStorage.setItem("language", value);
  }

  async function load(showLoading = false) {
    if (showLoading) setLoading(true);
    setLoadError("");
    const [dashboard, categories, items, crews, transactions, warehouseStock, crewStock] = await Promise.all([
      request("/dashboard"),
      request("/categories"),
      request("/items"),
      request("/crews"),
      request("/transactions"),
      request("/stock/warehouse"),
      request("/stock/crews"),
    ]);
    setData({ dashboard, categories, items, crews, transactions, warehouseStock, crewStock });
    setLoading(false);
  }

  async function run(action) {
    setMessage(null);
    try {
      await action();
      await load();
      setMessage({ type: "success", text: t.saved });
      return true;
    } catch (error) {
      setMessage({ type: "error", text: error.message });
      return false;
    }
  }

  useEffect(() => {
    load(true).catch((error) => {
      setLoading(false);
      setLoadError(error.message);
      setMessage({ type: "error", text: error.message });
    });
  }, []);

  return (
    <div className="app">
      <aside>
        <h1>{t.appName}</h1>
        <label className="language-switcher">
          <span>{t.language}</span>
          <select value={language} onChange={(e) => changeLanguage(e.target.value)}>
            <option value="en">English</option>
            <option value="el">Ελληνικά</option>
          </select>
        </label>
        {[
          ["dashboard", t.dashboard],
          ["categories", t.categories],
          ["items", t.items],
          ["crews", t.crews],
          ["transactions", t.transactions],
          ["stock", t.stock],
          ["reports", t.reports],
        ].map(([id, label]) => (
          <button key={id} className={tab === id ? "active" : ""} onClick={() => setTab(id)}>
            {label}
          </button>
        ))}
      </aside>
      <main>
        {message && <div className={message.type === "success" ? "notice" : "error"}>{message.text}</div>}
        {loading && <div className="panel-state">{t.loading}</div>}
        {!loading && loadError && <div className="panel-state error-state">{t.loadError}</div>}
        {!loading && !loadError && tab === "dashboard" && <Dashboard data={data} setTab={setTab} t={t} />}
        {!loading && !loadError && tab === "categories" && <Categories categories={data.categories} run={run} t={t} />}
        {!loading && !loadError && tab === "items" && <Items items={data.items} categories={data.categories} run={run} t={t} />}
        {!loading && !loadError && tab === "crews" && <Crews crews={data.crews} crewStock={data.crewStock} run={run} t={t} />}
        {!loading && !loadError && tab === "transactions" && <Transactions data={data} run={run} t={t} />}
        {!loading && !loadError && tab === "stock" && <Stock data={data} t={t} />}
        {!loading && !loadError && tab === "reports" && <Reports t={t} />}
      </main>
    </div>
  );
}

function Dashboard({ data, setTab, t }) {
  const dashboard = data.dashboard;
  if (!dashboard) return <Section title={t.dashboard}>{t.loading}</Section>;
  return (
    <Section title={t.dashboard}>
      <div className="metrics">
        <div><strong>{dashboard.active_items}</strong><span>{t.activeItems}</span></div>
        <div><strong>{dashboard.low_stock_items.length}</strong><span>{t.lowStockItems}</span></div>
      </div>
      <button className="primary" onClick={() => setTab("transactions")}>{t.createTransaction}</button>
      <h2>{t.lowStock}</h2>
      <WarehouseTable rows={dashboard.low_stock_items} t={t} emptyText={t.noLowStock} />
      <h2>{t.recentTransactions}</h2>
      <TransactionsTable rows={dashboard.recent_transactions} t={t} emptyText={t.noRecentTransactions} />
    </Section>
  );
}

function Categories({ categories, run, t }) {
  const [name, setName] = useState("");
  return (
    <Section title={t.categories}>
      <form onSubmit={(e) => {
        e.preventDefault();
        run(() => request("/categories", { method: "POST", body: JSON.stringify({ name }) })).then((ok) => {
          if (ok) setName("");
        });
      }}>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder={t.categoryName} required />
        <button className="primary">{t.create}</button>
      </form>
      <table><thead><tr><th>{t.name}</th><th>{t.status}</th><th></th></tr></thead><tbody>
        {categories.length === 0 && <EmptyRow colSpan={3} text={t.empty} />}
        {categories.map((c) => <tr key={c.id}><td>{c.name}</td><td>{c.active ? t.active : t.inactive}</td><td>{c.active && <button onClick={() => run(() => request(`/categories/${c.id}/inactive`, { method: "PATCH" }))}>{t.markInactive}</button>}</td></tr>)}
      </tbody></table>
    </Section>
  );
}

function Items({ items, categories, run, t }) {
  const activeCategories = categories.filter((c) => c.active);
  const emptyForm = { code: "", name: "", category_id: "", unit: "pcs", low_stock_threshold: 0, initial_stock: 0, initial_stock_date: today() };
  const [form, setForm] = useState(emptyForm);
  const update = (key, value) => setForm({ ...form, [key]: value });
  return (
    <Section title={t.items}>
      <form className="grid-form" onSubmit={(e) => {
        e.preventDefault();
        run(() => request("/items", { method: "POST", body: JSON.stringify({ ...form, category_id: Number(form.category_id) }) })).then((ok) => {
          if (ok) setForm({ ...emptyForm, initial_stock_date: today() });
        });
      }}>
        <input value={form.code} onChange={(e) => update("code", e.target.value)} placeholder={t.code} required />
        <input value={form.name} onChange={(e) => update("name", e.target.value)} placeholder={t.name} required />
        <select value={form.category_id} onChange={(e) => update("category_id", e.target.value)} required>
          <option value="">{t.category}</option>
          {activeCategories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <input value={form.unit} onChange={(e) => update("unit", e.target.value)} placeholder={t.unit} required />
        <input type="number" step="0.001" value={form.low_stock_threshold} onChange={(e) => update("low_stock_threshold", e.target.value)} placeholder={t.lowThreshold} />
        <input type="number" step="0.001" value={form.initial_stock} onChange={(e) => update("initial_stock", e.target.value)} placeholder={t.initialStock} />
        <input type="date" value={form.initial_stock_date} onChange={(e) => update("initial_stock_date", e.target.value)} />
        <button className="primary">{t.createItem}</button>
      </form>
      <table><thead><tr><th>{t.code}</th><th>{t.name}</th><th>{t.category}</th><th>{t.unit}</th><th>{t.warehouse}</th><th>{t.threshold}</th><th>{t.status}</th><th></th></tr></thead><tbody>
        {items.length === 0 && <EmptyRow colSpan={8} text={t.empty} />}
        {items.map((i) => <tr key={i.id} className={i.low_stock ? "warn" : ""}><td>{i.code}</td><td>{i.name}</td><td>{i.category_name}</td><td>{i.unit}</td><td className="quantity">{formatQuantity(i.warehouse_stock)}</td><td className="quantity">{formatQuantity(i.low_stock_threshold)}</td><td>{i.active ? t.active : t.inactive}</td><td>{i.active && <button onClick={() => run(() => request(`/items/${i.id}/inactive`, { method: "PATCH" }))}>{t.markInactive}</button>}</td></tr>)}
      </tbody></table>
    </Section>
  );
}

function Crews({ crews, crewStock, run, t }) {
  const [name, setName] = useState("");
  return (
    <Section title={t.crews}>
      <form onSubmit={(e) => {
        e.preventDefault();
        run(() => request("/crews", { method: "POST", body: JSON.stringify({ name }) })).then((ok) => {
          if (ok) setName("");
        });
      }}>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder={t.crewName} required />
        <button className="primary">{t.create}</button>
      </form>
      <table><thead><tr><th>{t.name}</th><th>{t.status}</th><th>{t.assignedStock}</th><th></th></tr></thead><tbody>
        {crews.length === 0 && <EmptyRow colSpan={4} text={t.empty} />}
        {crews.map((c) => <tr key={c.id}><td>{c.name}</td><td>{c.active ? t.active : t.inactive}</td><td>{crewStock.filter((s) => s.crew_id === c.id).map((s) => `${s.item_code}: ${formatQuantity(s.quantity)} ${s.unit}`).join(", ") || t.none}</td><td>{c.active && <button onClick={() => run(() => request(`/crews/${c.id}/inactive`, { method: "PATCH" }))}>{t.markInactive}</button>}</td></tr>)}
      </tbody></table>
    </Section>
  );
}

function Transactions({ data, run, t }) {
  const emptyForm = { date: today(), type: "PURCHASE", item_id: "", crew_id: "", quantity: "", notes: "" };
  const [form, setForm] = useState(emptyForm);
  const [filters, setFilters] = useState({ item_id: "", crew_id: "", type: "", date_from: "", date_to: "" });
  const needsCrew = crewTypes.has(form.type);
  const rows = useMemo(() => data.transactions.filter((t) => {
    return (!filters.item_id || t.item_id === Number(filters.item_id))
      && (!filters.crew_id || t.crew_id === Number(filters.crew_id))
      && (!filters.type || t.type === filters.type)
      && (!filters.date_from || t.date >= filters.date_from)
      && (!filters.date_to || t.date <= filters.date_to);
  }), [data.transactions, filters]);
  const activeItems = data.items.filter((i) => i.active);
  const activeCrews = data.crews.filter((c) => c.active);
  const update = (key, value) => setForm({ ...form, [key]: value });
  const updateType = (value) => setForm({ ...form, type: value, crew_id: crewTypes.has(value) ? form.crew_id : "" });
  return (
    <Section title={t.transactions}>
      <form className="grid-form" onSubmit={(e) => {
        e.preventDefault();
        const payload = {
          date: form.date,
          type: form.type,
          item_id: Number(form.item_id),
          quantity: form.quantity,
          crew_id: needsCrew ? Number(form.crew_id) : null,
          notes: form.notes || null,
        };
        run(() => request("/transactions", { method: "POST", body: JSON.stringify(payload) })).then((ok) => {
          if (ok) setForm({ ...emptyForm, date: today() });
        });
      }}>
        <select value={form.type} onChange={(e) => updateType(e.target.value)}>{transactionTypes.map((type) => <option key={type} value={type}>{t.transactionTypes[type]}</option>)}</select>
        <select value={form.item_id} onChange={(e) => update("item_id", e.target.value)} required><option value="">{t.item}</option>{activeItems.map((i) => <option key={i.id} value={i.id}>{i.code} - {i.name}</option>)}</select>
        {needsCrew && <select value={form.crew_id} onChange={(e) => update("crew_id", e.target.value)} required><option value="">{t.crew}</option>{activeCrews.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>}
        <input type="number" step="0.001" min="0.001" value={form.quantity} onChange={(e) => update("quantity", e.target.value)} placeholder={t.quantity} required />
        <input type="date" value={form.date} onChange={(e) => update("date", e.target.value)} required />
        <input value={form.notes} onChange={(e) => update("notes", e.target.value)} placeholder={t.notes} />
        <button className="primary">{t.saveTransaction}</button>
      </form>
      <h2>{t.historyFilters}</h2>
      <div className="filters">
        <select value={filters.item_id} onChange={(e) => setFilters({ ...filters, item_id: e.target.value })}><option value="">{t.allItems}</option>{data.items.map((i) => <option key={i.id} value={i.id}>{i.code}</option>)}</select>
        <select value={filters.crew_id} onChange={(e) => setFilters({ ...filters, crew_id: e.target.value })}><option value="">{t.allCrews}</option>{data.crews.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
        <select value={filters.type} onChange={(e) => setFilters({ ...filters, type: e.target.value })}><option value="">{t.allTypes}</option>{transactionTypes.map((type) => <option key={type} value={type}>{t.transactionTypes[type]}</option>)}</select>
        <input type="date" value={filters.date_from} onChange={(e) => setFilters({ ...filters, date_from: e.target.value })} />
        <input type="date" value={filters.date_to} onChange={(e) => setFilters({ ...filters, date_to: e.target.value })} />
      </div>
      <TransactionsTable rows={rows} t={t} emptyText={t.empty} />
    </Section>
  );
}

function Stock({ data, t }) {
  return (
    <Section title={t.stock}>
      <h2>{t.warehouseStock}</h2>
      <WarehouseTable rows={data.warehouseStock} t={t} />
      <h2>{t.crewStock}</h2>
      <table><thead><tr><th>{t.crew}</th><th>{t.code}</th><th>{t.item}</th><th>{t.quantity}</th><th>{t.unit}</th></tr></thead><tbody>
        {data.crewStock.length === 0 && <EmptyRow colSpan={5} text={t.noAssignedStock} />}
        {data.crewStock.map((s) => <tr key={`${s.crew_id}-${s.item_id}`}><td>{s.crew_name}</td><td>{s.item_code}</td><td>{s.item_name}</td><td className="quantity">{formatQuantity(s.quantity)}</td><td>{s.unit}</td></tr>)}
      </tbody></table>
    </Section>
  );
}

function Reports({ t }) {
  return (
    <Section title={t.reports}>
      <div className="report-links">
        <a href={`${API}/reports/warehouse-stock.xlsx`} download>{t.exportWarehouseStock}</a>
        <a href={`${API}/reports/crew-stock.xlsx`} download>{t.exportCrewStock}</a>
        <a href={`${API}/reports/transactions.xlsx`} download>{t.exportTransactionHistory}</a>
      </div>
    </Section>
  );
}

function WarehouseTable({ rows, t, emptyText }) {
  return <table><thead><tr><th>{t.code}</th><th>{t.item}</th><th>{t.category}</th><th>{t.quantity}</th><th>{t.unit}</th><th>{t.threshold}</th></tr></thead><tbody>
    {rows.length === 0 && <EmptyRow colSpan={6} text={emptyText || t.empty} />}
    {rows.map((s) => <tr key={s.item_id} className={s.low_stock ? "warn" : ""}><td>{s.item_code}</td><td>{s.item_name}</td><td>{s.category_name}</td><td className="quantity">{formatQuantity(s.quantity)}</td><td>{s.unit}</td><td className="quantity">{formatQuantity(s.low_stock_threshold)}</td></tr>)}
  </tbody></table>;
}

function TransactionsTable({ rows, t, emptyText }) {
  return <table><thead><tr><th>{t.date}</th><th>{t.type}</th><th>{t.item}</th><th>{t.crew}</th><th>{t.quantity}</th><th>{t.notes}</th></tr></thead><tbody>
    {rows.length === 0 && <EmptyRow colSpan={6} text={emptyText || t.empty} />}
    {rows.map((row) => <tr key={row.id}><td>{row.date}</td><td>{t.transactionTypes[row.type] || row.type}</td><td>{row.item_code} - {row.item_name}</td><td>{row.crew_name || ""}</td><td className="quantity">{formatQuantity(row.quantity)}</td><td>{row.notes || ""}</td></tr>)}
  </tbody></table>;
}

function EmptyRow({ colSpan, text }) {
  return <tr><td className="empty-state" colSpan={colSpan}>{text}</td></tr>;
}

function Section({ title, children }) {
  return <section><header><h1>{title}</h1></header>{children}</section>;
}

createRoot(document.getElementById("root")).render(<App />);
