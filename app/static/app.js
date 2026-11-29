/* Pakka web app. Plain JavaScript, no build step.
 *
 * Every text box marked .voice-input is meant to be filled by speaking:
 * with Wispr Flow (its dictation types into any focused box, in Hinglish too)
 * or, as a fallback, with the browser's own speech recognition via the mic button.
 */
"use strict";

const state = { config: null, settings: null, lang: localStorage.getItem("pakka.lang") || "hi", pollTimer: null };

// ------------------------------------------------------------------ i18n
const I18N = {
  en: {
    nav_home: "Home", nav_customers: "Customers", nav_settings: "Settings",
    ask_placeholder: "Ask: \"Saturday ke kitne orders hain?\"", ask: "Ask",
    new_order: "New order from a voice note", needs_attention: "Needs checking", upcoming: "Upcoming orders",
    no_orders: "No orders yet. Share a WhatsApp voice note to Pakka to start.",
    digest: "Tomorrow", speak: "Read aloud", whose: "Whose order is this?", new_customer: "New customer",
    name: "Name", phone: "Phone (optional)", save: "Save", play_note: "Play the full note",
    fix_title: "Fix by voice", fix_placeholder: "Say a change: \"time shaam 5 baje\"", apply: "Check change",
    confirm_title: "Confirm and reply", reply_placeholder: "Speak your reply: \"Haan ji, order pakka...\"",
    confirm: "Pakka karo (confirm)", open_whatsapp: "Send on WhatsApp", copy: "Copy message",
    mark_paid: "Advance received", mark_delivered: "Mark delivered", cancel_order: "Cancel order", delete: "Delete",
    keep_audio: "Keep the voice note after confirming", retry: "Try again", transcript: "What the customer said",
    processing: "Listening to the note...", unclear: "Audio not clear. Please play it or ask the customer to resend.",
    failed: "Could not read this note.", ask_customer: "Ask the customer", is_this_right: "Is this right?",
    yes: "Yes", no: "No", copied: "Copied", saved: "Saved", upload_title: "Add a voice note",
    upload_hint: "Best way: in WhatsApp, long-press the voice note, tap Share, choose Pakka.",
    choose_file: "Choose audio file", record: "Record", stop: "Stop", or_type: "Or dictate / paste what the customer said",
    note_placeholder: "Dictate with Wispr Flow or paste the customer's message", read_note: "Read this note",
    business_name: "Business name", upi: "UPI ID for payments", language: "Language", owner_phone: "Your phone",
    customers_title: "Customers", settings_title: "Settings", missing_time: "Delivery time kya rakhna hai?",
    missing_date: "Delivery kis din chahiye?", missing_item: "Kya order karna hai?", missing_quantity: "Kitna chahiye?",
    missing_advance: "Advance kitna bhejenge?", pending: "pending payments", voice_tip: "Tip: tap a box and speak with Wispr Flow.",
    token_title: "Enter access token", order: "Order",
  },
  hi: {
    nav_home: "Home", nav_customers: "Customers", nav_settings: "Settings",
    ask_placeholder: "Poochiye: \"Saturday ke kitne orders hain?\"", ask: "Poochho",
    new_order: "Naya order (voice note se)", needs_attention: "Check karna hai", upcoming: "Aane wale orders",
    no_orders: "Abhi koi order nahi. WhatsApp voice note ko Pakka par share kijiye.",
    digest: "Kal", speak: "Sunao", whose: "Kiska order hai?", new_customer: "Naya customer",
    name: "Naam", phone: "Phone (optional)", save: "Save", play_note: "Poora note sunao",
    fix_title: "Bolkar badlo", fix_placeholder: "Boliye: \"time shaam 5 baje\"", apply: "Check karo",
    confirm_title: "Pakka karo aur reply bhejo", reply_placeholder: "Reply boliye: \"Haan ji, order pakka...\"",
    confirm: "Pakka karo", open_whatsapp: "WhatsApp par bhejo", copy: "Message copy karo",
    mark_paid: "Advance mil gaya", mark_delivered: "Deliver ho gaya", cancel_order: "Order cancel", delete: "Delete",
    keep_audio: "Confirm ke baad bhi voice note rakho", retry: "Phir se try karo", transcript: "Customer ne kya kaha",
    processing: "Note sun raha hoon...", unclear: "Awaaz saaf nahi hai. Note sunkar dekhiye ya customer se dobara bhejne ko kahiye.",
    failed: "Ye note padh nahi paaya.", ask_customer: "Customer se poochho", is_this_right: "Sahi hai?",
    yes: "Haan", no: "Nahi", copied: "Copy ho gaya", saved: "Save ho gaya", upload_title: "Voice note jodo",
    upload_hint: "Sabse aasaan: WhatsApp mein voice note dabake rakho, Share dabao, Pakka chuno.",
    choose_file: "Audio file chuno", record: "Record", stop: "Stop", or_type: "Ya customer ki baat bolkar / paste karke likho",
    note_placeholder: "Wispr Flow se boliye ya message paste kijiye", read_note: "Note padho",
    business_name: "Business ka naam", upi: "Payment ke liye UPI ID", language: "Bhasha", owner_phone: "Aapka phone",
    customers_title: "Customers", settings_title: "Settings", missing_time: "Delivery time kya rakhna hai?",
    missing_date: "Delivery kis din chahiye?", missing_item: "Kya order karna hai?", missing_quantity: "Kitna chahiye?",
    missing_advance: "Advance kitna bhejenge?", pending: "payment baaki", voice_tip: "Tip: box par tap karke Wispr Flow se boliye.",
    token_title: "Access token daaliye", order: "Order",
  },
  kn: {
    nav_home: "ಮನೆ", nav_customers: "ಗ್ರಾಹಕರು", nav_settings: "ಸೆಟ್ಟಿಂಗ್ಸ್",
    ask_placeholder: "ಕೇಳಿ: \"ಶನಿವಾರ ಎಷ್ಟು ಆರ್ಡರ್?\"", ask: "ಕೇಳಿ",
    new_order: "ಹೊಸ ಆರ್ಡರ್ (ವಾಯ್ಸ್ ನೋಟ್)", needs_attention: "ಪರಿಶೀಲಿಸಿ", upcoming: "ಮುಂದಿನ ಆರ್ಡರ್‌ಗಳು",
    no_orders: "ಇನ್ನೂ ಆರ್ಡರ್ ಇಲ್ಲ. WhatsApp ವಾಯ್ಸ್ ನೋಟ್ ಅನ್ನು Pakka ಗೆ ಶೇರ್ ಮಾಡಿ.",
    digest: "ನಾಳೆ", speak: "ಕೇಳಿಸಿ", whose: "ಯಾರ ಆರ್ಡರ್?", new_customer: "ಹೊಸ ಗ್ರಾಹಕ",
    name: "ಹೆಸರು", phone: "ಫೋನ್ (ಐಚ್ಛಿಕ)", save: "ಉಳಿಸಿ", play_note: "ಪೂರ್ತಿ ನೋಟ್ ಕೇಳಿ",
    fix_title: "ಮಾತಿನಲ್ಲಿ ಬದಲಿಸಿ", fix_placeholder: "ಹೇಳಿ: \"ಸಂಜೆ 5 ಗಂಟೆ\"", apply: "ಪರಿಶೀಲಿಸಿ",
    confirm_title: "ಪಕ್ಕಾ ಮಾಡಿ, ಉತ್ತರ ಕಳುಹಿಸಿ", reply_placeholder: "ಉತ್ತರ ಹೇಳಿ",
    confirm: "ಪಕ್ಕಾ ಮಾಡಿ", open_whatsapp: "WhatsApp ನಲ್ಲಿ ಕಳುಹಿಸಿ", copy: "ಕಾಪಿ ಮಾಡಿ",
    mark_paid: "ಮುಂಗಡ ಬಂತು", mark_delivered: "ಡೆಲಿವರಿ ಆಯಿತು", cancel_order: "ರದ್ದು", delete: "ಅಳಿಸಿ",
    keep_audio: "ವಾಯ್ಸ್ ನೋಟ್ ಇಟ್ಟುಕೊಳ್ಳಿ", retry: "ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ", transcript: "ಗ್ರಾಹಕರು ಹೇಳಿದ್ದು",
    processing: "ನೋಟ್ ಕೇಳುತ್ತಿದ್ದೇನೆ...", unclear: "ಧ್ವನಿ ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ.", failed: "ಈ ನೋಟ್ ಓದಲಾಗಲಿಲ್ಲ.",
    ask_customer: "ಗ್ರಾಹಕರನ್ನು ಕೇಳಿ", is_this_right: "ಸರಿನಾ?", yes: "ಹೌದು", no: "ಇಲ್ಲ", copied: "ಕಾಪಿ ಆಯಿತು",
    saved: "ಉಳಿಸಲಾಗಿದೆ", upload_title: "ವಾಯ್ಸ್ ನೋಟ್ ಸೇರಿಸಿ",
    upload_hint: "WhatsApp ನಲ್ಲಿ ವಾಯ್ಸ್ ನೋಟ್ ಒತ್ತಿ ಹಿಡಿದು Share > Pakka ಆಯ್ಕೆಮಾಡಿ.",
    choose_file: "ಆಡಿಯೋ ಫೈಲ್ ಆಯ್ಕೆ", record: "ರೆಕಾರ್ಡ್", stop: "ನಿಲ್ಲಿಸಿ", or_type: "ಅಥವಾ ಗ್ರಾಹಕರ ಮಾತನ್ನು ಹೇಳಿ / ಪೇಸ್ಟ್ ಮಾಡಿ",
    note_placeholder: "Wispr Flow ನಲ್ಲಿ ಹೇಳಿ ಅಥವಾ ಪೇಸ್ಟ್ ಮಾಡಿ", read_note: "ನೋಟ್ ಓದಿ",
    business_name: "ವ್ಯಾಪಾರದ ಹೆಸರು", upi: "UPI ID", language: "ಭಾಷೆ", owner_phone: "ನಿಮ್ಮ ಫೋನ್",
    customers_title: "ಗ್ರಾಹಕರು", settings_title: "ಸೆಟ್ಟಿಂಗ್ಸ್", missing_time: "ಡೆಲಿವರಿ ಸಮಯ ಎಷ್ಟು?",
    missing_date: "ಯಾವ ದಿನ ಬೇಕು?", missing_item: "ಏನು ಬೇಕು?", missing_quantity: "ಎಷ್ಟು ಬೇಕು?",
    missing_advance: "ಮುಂಗಡ ಎಷ್ಟು?", pending: "ಪೇಮೆಂಟ್ ಬಾಕಿ", voice_tip: "ಸಲಹೆ: ಬಾಕ್ಸ್ ಒತ್ತಿ Wispr Flow ನಲ್ಲಿ ಮಾತನಾಡಿ.",
    token_title: "ಟೋಕನ್ ನಮೂದಿಸಿ", order: "ಆರ್ಡರ್",
  },
};
const FIELD_LABELS = {
  en: { item: "Item", quantity: "Quantity", price: "Price", advance: "Advance", delivery_date: "Date", delivery_time: "Time", address: "Address", notes: "Notes", customer_name: "Name said" },
  hi: { item: "Item", quantity: "Kitna", price: "Price", advance: "Advance", delivery_date: "Din", delivery_time: "Time", address: "Address", notes: "Notes", customer_name: "Naam" },
  kn: { item: "ಐಟಂ", quantity: "ಪ್ರಮಾಣ", price: "ಬೆಲೆ", advance: "ಮುಂಗಡ", delivery_date: "ದಿನ", delivery_time: "ಸಮಯ", address: "ವಿಳಾಸ", notes: "ಟಿಪ್ಪಣಿ", customer_name: "ಹೆಸರು" },
};
const FIELD_ORDER = ["item", "quantity", "delivery_date", "delivery_time", "address", "advance", "price", "notes", "customer_name"];
const SPEECH_LANG = { en: "en-IN", hi: "hi-IN", kn: "kn-IN" };

const tr = (k) => (I18N[state.lang] && I18N[state.lang][k]) || I18N.en[k] || k;

// ------------------------------------------------------------------ dom helpers
function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  for (const c of children.flat()) {
    if (c === null || c === undefined || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}
const $ = (sel, root = document) => root.querySelector(sel);

function toast(msg, ms = 2600) {
  const el = $("#toast");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toast.t);
  toast.t = setTimeout(() => (el.hidden = true), ms);
}

function speak(text) {
  if (!("speechSynthesis" in window) || !text) return;
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = SPEECH_LANG[state.lang] || "hi-IN";
  u.rate = 0.95;
  window.speechSynthesis.speak(u);
}

function ask(title, bodyNode) {
  const dlg = $("#confirm-dialog");
  $("#confirm-title").textContent = title;
  const body = $("#confirm-body");
  body.replaceChildren(bodyNode || "");
  $("#confirm-yes").textContent = tr("yes");
  $("#confirm-no").textContent = tr("no");
  return new Promise((resolve) => {
    dlg.addEventListener("close", () => resolve(dlg.returnValue === "yes"), { once: true });
    dlg.showModal();
  });
}

// ------------------------------------------------------------------ api
async function api(path, opts = {}) {
  const init = { headers: {}, credentials: "same-origin", ...opts };
  if (opts.json !== undefined) {
    init.body = JSON.stringify(opts.json);
    init.headers["Content-Type"] = "application/json";
    init.method = init.method || "POST";
  }
  const res = await fetch(path, init);
  if (res.status === 401) {
    await login();
    return api(path, opts);
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = typeof data.detail === "string" ? data.detail : "Request failed";
    throw new Error(detail);
  }
  return data;
}

async function login() {
  const input = h("input", { type: "password", autocomplete: "current-password" });
  const ok = await ask(tr("token_title"), input);
  if (!ok) throw new Error("Access token required");
  const res = await fetch("/api/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token: input.value }) });
  if (!res.ok) throw new Error("Wrong token");
}

// ------------------------------------------------------------------ voice input
/* The mic button dictates through the Wispr Flow API when the server has a key
 * (with business names, the text already in the box and, for replies, the
 * customer's note as context). Without a key it falls back to the browser's
 * speech recognition. Either way, the Wispr Flow app's own dictation also works
 * in every box. */
async function dictateWithWispr(mic, input, { purpose, orderId }) {
  if (mic.recorder && mic.recorder.state === "recording") { mic.recorder.stop(); return; }
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
  } catch (err) { toast(err.message); return; }
  const chunks = [];
  const rec = new MediaRecorder(stream);
  mic.recorder = rec;
  rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
  rec.onstop = async () => {
    clearTimeout(mic.limit);
    stream.getTracks().forEach((t) => t.stop());
    mic.classList.remove("listening");
    mic.classList.add("busy");
    mic.setAttribute("aria-label", "Wispr Flow is writing");
    const fd = new FormData();
    fd.append("file", new Blob(chunks, { type: rec.mimeType || "audio/webm" }), "dictation.webm");
    fd.append("purpose", purpose);
    fd.append("lang", state.lang);
    fd.append("before_text", input.value);
    if (orderId) fd.append("order_id", orderId);
    try {
      const r = await api("/api/dictate", { method: "POST", body: fd });
      input.value = input.value ? input.value.replace(/\s*$/, " ") + r.text : r.text;
      input.dispatchEvent(new Event("input"));
      input.focus();
    } catch (err) { toast(err.message); } finally {
      mic.classList.remove("busy");
      mic.setAttribute("aria-label", "Speak with Wispr Flow");
    }
  };
  rec.start();
  mic.classList.add("listening");
  mic.setAttribute("aria-label", "Stop and send to Wispr Flow");
  mic.limit = setTimeout(() => rec.state === "recording" && rec.stop(), (state.config.max_dictation_seconds || 120) * 1000);
}

function dictateWithBrowser(mic, input) {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) return toast(tr("voice_tip"));
  const rec = new Recognition();
  rec.lang = SPEECH_LANG[state.lang];
  rec.interimResults = true;
  mic.classList.add("listening");
  const base = input.value ? input.value + " " : "";
  rec.onresult = (e) => { input.value = base + Array.from(e.results).map((r) => r[0].transcript).join(" "); };
  rec.onend = () => mic.classList.remove("listening");
  rec.onerror = () => mic.classList.remove("listening");
  rec.start();
}

function voiceBox({ placeholder, multiline = false, onSubmit, submitLabel, id, purpose = "note", orderId = null }) {
  const input = multiline
    ? h("textarea", { class: "voice-input", placeholder, id, rows: 3 })
    : h("input", { type: "text", class: "voice-input", placeholder, id, enterkeyhint: "send" });
  const wispr = !!(state.config && state.config.wispr) && !!navigator.mediaDevices && "MediaRecorder" in window;
  const browserSpeech = !!(window.SpeechRecognition || window.webkitSpeechRecognition);
  const mic = h("button", { type: "button", class: "mic", "aria-label": wispr ? "Speak with Wispr Flow" : "Speak" });
  if (!wispr && !browserSpeech) mic.hidden = true;
  mic.addEventListener("click", () => (wispr ? dictateWithWispr(mic, input, { purpose, orderId }) : dictateWithBrowser(mic, input)));
  const submit = h("button", { type: "submit", class: "btn navy" }, submitLabel);
  const engine = wispr
    ? h("span", { class: "flow-badge", title: "Dictation by the Wispr Flow API" }, "Wispr Flow")
    : h("span", { class: "hint" }, tr("voice_tip"));
  const form = h("form", { class: "stack" },
    h("div", { class: "voice-box" }, input, mic),
    h("div", { class: "row" }, engine, h("span", { class: "grow" }), submit));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return input.focus();
    submit.disabled = true;
    try { await onSubmit(text, input); } catch (err) { toast(err.message); } finally { submit.disabled = false; }
  });
  if (!multiline) input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); form.requestSubmit(); } });
  return form;
}

// ------------------------------------------------------------------ shared pieces
function whenLabel(o) {
  const d = o.fields?.delivery_date;
  const t = o.fields?.delivery_time;
  const parts = [];
  if (d && d.value) parts.push(d.display.replace(/^(Today|Tomorrow) \((.*)\)$/, "$1"));
  if (t && t.value) parts.push(t.display);
  return parts.join(" ") || "-";
}

function orderSummary(o) {
  const f = o.fields || {};
  const qty = f.quantity?.value ? f.quantity.display : "";
  const item = f.item?.value ? f.item.display : "";
  // "2 tiffin" + "tiffin" should read "2 tiffin", not "2 tiffin tiffin"
  const what = item && qty.toLowerCase().endsWith(item.toLowerCase()) ? qty : [qty, item].filter(Boolean).join(" ");
  if (o.state === "processing") return tr("processing");
  if (o.state === "unclear") return tr("unclear");
  if (o.state === "failed") return o.error || tr("failed");
  return what || (o.transcript || "").slice(0, 60);
}

function orderItem(o) {
  const flagged = Object.values(o.fields || {}).some((f) => f.status !== "ok");
  const badge = o.state === "draft" && flagged ? "check" : o.state;
  return h("a", { class: "order-item", href: `#/orders/${o.id}` },
    h("div", { class: "when" }, whenLabel(o)),
    h("div", { class: "what" }, h("strong", {}, o.customer_name || `${tr("order")} #${o.id}`), h("span", { class: "muted small" }, orderSummary(o))),
    h("span", { class: `badge ${badge}` }, badge));
}

function setBanner() {
  const b = $("#banner");
  if (state.config && !state.config.speech) {
    b.textContent = state.config.speech_message;
    b.hidden = false;
  } else b.hidden = true;
}

// ------------------------------------------------------------------ views
async function viewHome(root) {
  const answerBox = h("div", { class: "stack" });
  root.append(
    h("section", { class: "card" },
      h("h1", {}, tr("ask")),
      voiceBox({
        placeholder: tr("ask_placeholder"), submitLabel: tr("ask"), purpose: "ask",
        onSubmit: async (text) => {
          const r = await api("/api/ask", { json: { text, lang: state.lang } });
          answerBox.replaceChildren(h("p", { class: "answer" }, r.answer), h("ul", { class: "order-list" }, r.orders.map((o) => h("li", {}, orderItem(o)))));
          speak(r.answer);
        },
      }),
      answerBox),
    h("a", { class: "btn primary big", href: "#/new" }, "+ " + tr("new_order")),
  );
  const digestCard = h("section", { class: "card soft" }, h("span", { class: "spinner" }));
  const lists = h("div");
  root.append(h("div", { style: "height:1rem" }), digestCard, lists);

  const [digest, orders] = await Promise.all([
    api(`/api/digest?lang=${state.lang}`),
    api("/api/orders?state=processing,draft,unclear,failed,confirmed&upcoming=false"),
  ]);
  digestCard.replaceChildren(
    h("div", { class: "row" },
      h("h2", { class: "grow" }, `${tr("digest")}: ${new Date(digest.date + "T00:00:00").toLocaleDateString(SPEECH_LANG[state.lang], { weekday: "short", day: "numeric", month: "short" })}`),
      h("button", { class: "btn", type: "button", onclick: () => speak(digest.text) }, tr("speak"))),
    h("p", {}, digest.text));

  const attention = orders.filter((o) => ["processing", "draft", "unclear", "failed"].includes(o.state));
  const upcoming = orders.filter((o) => o.state === "confirmed");
  if (!orders.length) lists.append(h("p", { class: "empty" }, tr("no_orders")));
  if (attention.length) lists.append(h("h2", { class: "section-title" }, tr("needs_attention")), h("ul", { class: "order-list" }, attention.map((o) => h("li", {}, orderItem(o)))));
  if (upcoming.length) lists.append(h("h2", { class: "section-title" }, tr("upcoming")), h("ul", { class: "order-list" }, upcoming.map((o) => h("li", {}, orderItem(o)))));
}

async function viewNew(root, params) {
  if (params.get("error")) toast(params.get("error") === "503" ? state.config.speech_message : tr("failed"));
  const customers = await api("/api/customers");
  const picker = h("select", { class: "field", id: "new-customer" }, h("option", { value: "" }, "-"), customers.map((c) => h("option", { value: c.id }, c.name)));
  const speechOn = state.config.speech;

  const file = h("input", { type: "file", accept: "audio/*,.opus,.ogg,.m4a,.mp3,.aac,.amr,.wav", id: "audio-file", disabled: !speechOn });
  const uploadBtn = h("button", { class: "btn primary", type: "button", disabled: !speechOn }, tr("choose_file"));
  uploadBtn.addEventListener("click", () => file.click());
  file.addEventListener("change", () => file.files[0] && upload(file.files[0], file.files[0].name));

  const recBtn = h("button", { class: "btn", type: "button", disabled: !speechOn || !navigator.mediaDevices }, tr("record"));
  let recorder = null;
  recBtn.addEventListener("click", async () => {
    if (recorder && recorder.state === "recording") { recorder.stop(); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks = [];
      recorder = new MediaRecorder(stream);
      recorder.ondataavailable = (e) => chunks.push(e.data);
      recorder.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        recBtn.textContent = tr("record");
        upload(new Blob(chunks, { type: recorder.mimeType || "audio/webm" }), "recording.webm");
      };
      recorder.start();
      recBtn.textContent = tr("stop");
    } catch (err) { toast(err.message); }
  });

  async function upload(blob, name) {
    const fd = new FormData();
    fd.append("file", blob, name);
    if (picker.value) fd.append("customer_id", picker.value);
    try {
      const r = await api("/api/orders/audio", { method: "POST", body: fd });
      location.hash = `#/orders/${r.id}`;
    } catch (err) { toast(err.message); }
  }

  root.append(
    h("h1", {}, tr("new_order")),
    h("section", { class: "card stack" },
      h("label", { for: "new-customer" }, tr("whose")), picker),
    h("section", { class: "card stack" },
      h("h2", {}, tr("upload_title")),
      h("p", { class: "muted" }, tr("upload_hint")),
      !speechOn ? h("p", { class: "badge check" }, state.config.speech_message) : null,
      h("div", { class: "row" }, uploadBtn, recBtn, file)),
    h("section", { class: "card stack" },
      h("h2", {}, tr("or_type")),
      voiceBox({
        placeholder: tr("note_placeholder"), multiline: true, submitLabel: tr("read_note"), purpose: "note",
        onSubmit: async (text) => {
          const o = await api("/api/orders/text", { json: { text, customer_id: picker.value ? Number(picker.value) : null } });
          location.hash = `#/orders/${o.id}`;
        },
      })),
  );
  file.hidden = true;
}

function highlight(transcript, f) {
  const box = h("div", { class: "transcript", id: "transcript" });
  if (!transcript) return box;
  if (!f || f.start == null) { box.textContent = transcript; return box; }
  box.append(transcript.slice(0, f.start), h("mark", {}, transcript.slice(f.start, f.end)), transcript.slice(f.end));
  return box;
}

async function viewOrder(root, id) {
  let o = await api(`/api/orders/${id}`);
  const labels = FIELD_LABELS[state.lang] || FIELD_LABELS.en;
  root.append(h("p", {}, h("a", { href: "#/" }, "< " + tr("nav_home"))));

  if (o.state === "processing") {
    root.append(h("section", { class: "card row" }, h("span", { class: "spinner" }), h("strong", {}, tr("processing"))));
    state.pollTimer = setTimeout(() => route(), 1500);
    return;
  }

  const head = h("section", { class: "card stack" });
  root.append(head);
  head.append(h("div", { class: "row" },
    h("h1", { class: "grow" }, o.customer_name || `${tr("order")} #${o.id}`),
    h("span", { class: `badge ${o.state}` }, o.state)));

  // Whose order is this?
  if (!o.customer_id) {
    const customers = await api("/api/customers");
    const nameIn = h("input", { type: "text", placeholder: tr("name"), class: "voice-input", value: o.fields?.customer_name?.value || "" });
    const phoneIn = h("input", { type: "tel", placeholder: tr("phone"), inputmode: "tel" });
    const pick = async (cid) => { o = await api(`/api/orders/${o.id}`, { method: "PATCH", json: { customer_id: cid } }); route(); };
    head.append(h("div", { class: "card soft stack" },
      h("h2", {}, tr("whose")),
      h("div", { class: "row" }, customers.slice(0, 8).map((c) => h("button", { class: "btn", type: "button", onclick: () => pick(c.id) }, c.name))),
      h("form", { class: "stack", onsubmit: async (e) => {
        e.preventDefault();
        if (!nameIn.value.trim()) return nameIn.focus();
        const c = await api("/api/customers", { json: { name: nameIn.value.trim(), phone: phoneIn.value.trim() || null } });
        pick(c.id);
      } }, h("label", {}, tr("new_customer")), nameIn, phoneIn, h("button", { class: "btn navy", type: "submit" }, tr("save")))));
  }

  if (o.state === "unclear" || o.state === "failed") {
    head.append(h("p", { class: "badge failed" }, o.state === "unclear" ? tr("unclear") : (o.error || tr("failed"))));
    if (o.source === "audio" && o.audio_path) head.append(h("button", { class: "btn", type: "button", onclick: async () => { await api(`/api/orders/${o.id}/retry`, { method: "POST" }); route(); } }, tr("retry")));
  }

  // Audio
  const hasAudio = o.source === "audio" && o.audio_path;
  const player = hasAudio ? h("audio", { src: `/api/orders/${o.id}/audio`, preload: "metadata" }) : null;
  let stopAt = null;
  if (player) {
    player.addEventListener("timeupdate", () => { if (stopAt !== null && player.currentTime >= stopAt) { player.pause(); stopAt = null; } });
    head.append(h("button", { class: "btn", type: "button", onclick: () => { stopAt = null; player.currentTime = 0; player.play(); } }, "▶ " + tr("play_note")), player);
  }

  // Chips
  const fields = o.fields || {};
  const transcriptHolder = h("div");
  const chips = h("div", { class: "chips" });
  for (const key of FIELD_ORDER) {
    const f = fields[key];
    if (!f) continue;
    const canPlay = player && f.t_start != null;
    const chip = h("button", { type: "button", class: `chip ${f.status}`, "aria-label": `${labels[key]}: ${f.display}` },
      canPlay ? h("span", { class: "play" }, "▶") : null,
      h("span", { class: "k" }, labels[key] || key),
      h("span", { class: "v" }, f.display),
      f.status !== "ok" && f.reason ? h("span", { class: "r" }, f.reason) : null);
    chip.addEventListener("click", () => {
      chips.querySelectorAll(".chip").forEach((c) => c.classList.remove("playing"));
      chip.classList.add("playing");
      transcriptHolder.replaceChildren(highlight(o.transcript, f));
      if (canPlay) {
        player.currentTime = Math.max(0, f.t_start - 0.5);
        stopAt = f.t_end + 0.5;
        player.play();
      }
    });
    chips.append(chip);
  }
  transcriptHolder.append(highlight(o.transcript, null));
  root.append(h("section", { class: "card stack" }, chips, h("h3", {}, tr("transcript")), transcriptHolder,
    o.timing === "estimated" ? h("p", { class: "hint" }, "Audio positions are estimated.") : null));

  // Suggested question for missing details
  const missing = ["item", "quantity", "delivery_date", "delivery_time"].filter((k) => fields[k] && fields[k].status === "missing");
  if (fields.advance && fields.advance.value == null) missing.push("advance");
  if (missing.length && ["draft"].includes(o.state)) {
    const q = missing.map((k) => tr("missing_" + k.replace("delivery_", ""))).join(" ");
    const link = `https://wa.me/${(o.customer_phone || "").replace(/\D/g, "").replace(/^(\d{10})$/, "91$1")}?text=${encodeURIComponent(q)}`;
    root.append(h("section", { class: "card soft stack" }, h("h3", {}, tr("ask_customer")), h("p", {}, q),
      h("a", { class: "btn", href: link, target: "_blank", rel: "noopener" }, tr("open_whatsapp"))));
  }

  if (["draft", "confirmed"].includes(o.state)) {
    // Fix by voice
    root.append(h("section", { class: "card stack" }, h("h2", {}, tr("fix_title")),
      voiceBox({
        placeholder: tr("fix_placeholder"), submitLabel: tr("apply"), purpose: "fix", orderId: o.id,
        onSubmit: async (text, input) => {
          const p = await api(`/api/orders/${o.id}/command`, { json: { text, lang: state.lang } });
          speak(p.readback);
          if (!p.understood) { toast(p.readback); return; }
          const ok = await ask(tr("is_this_right"), h("p", { class: "answer" }, p.readback));
          if (!ok) return;
          await api(`/api/orders/${o.id}/apply`, { json: { changes: p.changes, mark_paid: p.mark_paid } });
          input.value = "";
          toast(tr("saved"));
          route();
        },
      })));
  }

  if (o.state === "draft") {
    const result = h("div", { class: "stack" });
    root.append(h("section", { class: "card stack" }, h("h2", {}, tr("confirm_title")),
      voiceBox({
        placeholder: tr("reply_placeholder"), multiline: true, submitLabel: tr("confirm"), purpose: "reply", orderId: o.id,
        onSubmit: async (text) => {
          const r = await api(`/api/orders/${o.id}/confirm`, { json: { reply: text, lang: state.lang } });
          speak(r.speech);
          showMessage(result, r.message, r.whatsapp_link);
        },
      }),
      h("label", { class: "row small" }, h("input", { type: "checkbox", checked: o.keep_audio, onchange: (e) => api(`/api/orders/${o.id}`, { method: "PATCH", json: { keep_audio: e.target.checked } }) }), tr("keep_audio")),
      result));
  }

  if (o.state === "confirmed" && o.message) {
    const box = h("div", { class: "stack" });
    const wa = `https://wa.me/${(o.customer_phone || "").replace(/\D/g, "").replace(/^(\d{10})$/, "91$1")}?text=${encodeURIComponent(o.message)}`;
    showMessage(box, o.message, wa);
    root.append(h("section", { class: "card stack" }, box));
  }

  // Actions
  const act = (label, json, cls = "btn") => h("button", { class: cls, type: "button", onclick: async () => { await api(`/api/orders/${o.id}`, { method: "PATCH", json }); toast(tr("saved")); route(); } }, label);
  const actions = h("section", { class: "row" });
  if (o.state === "confirmed" && fields.advance?.value && !o.advance_paid) actions.append(act(tr("mark_paid"), { advance_paid: true }, "btn primary"));
  if (o.state === "confirmed") actions.append(act(tr("mark_delivered"), { state: "delivered" }));
  if (["draft", "confirmed"].includes(o.state)) actions.append(act(tr("cancel_order"), { state: "cancelled" }, "btn danger"));
  actions.append(h("button", { class: "btn danger", type: "button", onclick: async () => {
    if (!(await ask(tr("delete") + "?", h("p", {}, orderSummary(o))))) return;
    await api(`/api/orders/${o.id}`, { method: "DELETE" });
    location.hash = "#/";
  } }, tr("delete")));
  root.append(actions);
}

function showMessage(container, message, waLink) {
  container.replaceChildren(
    h("pre", { class: "message" }, message),
    h("div", { class: "row" },
      h("a", { class: "btn primary", href: waLink, target: "_blank", rel: "noopener" }, tr("open_whatsapp")),
      h("button", { class: "btn", type: "button", onclick: async () => { await navigator.clipboard.writeText(message); toast(tr("copied")); } }, tr("copy"))));
}

async function viewCustomers(root) {
  const list = await api("/api/customers");
  const name = h("input", { type: "text", class: "voice-input", placeholder: tr("name") });
  const phone = h("input", { type: "tel", placeholder: tr("phone"), inputmode: "tel" });
  root.append(
    h("h1", {}, tr("customers_title")),
    h("form", { class: "card stack", onsubmit: async (e) => {
      e.preventDefault();
      if (!name.value.trim()) return name.focus();
      await api("/api/customers", { json: { name: name.value.trim(), phone: phone.value.trim() || null } });
      toast(tr("saved"));
      route();
    } }, h("h2", {}, tr("new_customer")), name, phone, h("button", { class: "btn navy", type: "submit" }, tr("save"))),
    list.length ? h("ul", { class: "order-list" }, list.map((c) => h("li", { class: "order-item" },
      h("div", { class: "what" }, h("strong", {}, c.name), h("span", { class: "muted small" }, c.phone || "-")),
      c.phone ? h("a", { class: "btn", href: `https://wa.me/${c.phone.replace(/\D/g, "").replace(/^(\d{10})$/, "91$1")}`, target: "_blank", rel: "noopener" }, "WhatsApp") : null)))
      : h("p", { class: "empty" }, "-"));
}

async function viewSettings(root) {
  const s = await api("/api/settings");
  const field = (key, label, attrs = {}) => {
    const input = h("input", { type: "text", id: `set-${key}`, value: s[key] || "", ...attrs });
    return [h("label", { for: `set-${key}` }, label), input];
  };
  const lang = h("select", { class: "field", id: "set-language" },
    [["hi", "Hinglish / हिंदी"], ["en", "English"], ["kn", "ಕನ್ನಡ"]].map(([v, l]) => h("option", { value: v, selected: s.language === v }, l)));
  const form = h("form", { class: "card stack" },
    ...field("business_name", tr("business_name")),
    ...field("upi_vpa", tr("upi"), { placeholder: "yourname@okaxis", autocapitalize: "off", spellcheck: "false" }),
    ...field("owner_phone", tr("owner_phone"), { type: "tel", inputmode: "tel" }),
    h("label", { for: "set-language" }, tr("language")), lang,
    h("button", { class: "btn navy", type: "submit" }, tr("save")));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api("/api/settings", { method: "PUT", json: {
        business_name: $("#set-business_name").value, upi_vpa: $("#set-upi_vpa").value,
        owner_phone: $("#set-owner_phone").value, language: lang.value,
      } });
      setLang(lang.value);
      toast(tr("saved"));
    } catch (err) { toast(err.message); }
  });
  const cfg = state.config;
  root.append(h("h1", {}, tr("settings_title")), form,
    h("section", { class: "card small muted stack" },
      h("div", {}, `Wispr Flow dictation: ${cfg.wispr ? "on (Wispr Flow API)" : "Wispr Flow app or browser mic - API key not set"}`),
      h("div", {}, `Speech to text for customer notes: ${cfg.speech ? "on (Sarvam)" : "off - key not set"}`),
      h("div", {}, `Cross-check model: ${cfg.second_asr}`),
      h("div", {}, `AI extraction: ${cfg.llm ? "on" : "off - rules only"}`),
      h("div", {}, `Version ${cfg.version}`)));
}

// ------------------------------------------------------------------ router
function setLang(lang) {
  state.lang = lang;
  localStorage.setItem("pakka.lang", lang);
  document.documentElement.lang = lang;
  $("#lang").value = lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => (el.textContent = tr(el.dataset.i18n)));
}

async function route() {
  clearTimeout(state.pollTimer);
  const root = $("#view");
  const [path, query] = (location.hash.slice(1) || "/").split("?");
  const params = new URLSearchParams(query || "");
  document.querySelectorAll(".topnav a").forEach((a) => a.classList.toggle("active", a.getAttribute("href") === "#" + path));
  const fresh = h("div");
  try {
    const m = path.match(/^\/orders\/(\d+)$/);
    if (m) await viewOrder(fresh, m[1]);
    else if (path === "/new") await viewNew(fresh, params);
    else if (path === "/customers") await viewCustomers(fresh);
    else if (path === "/settings") await viewSettings(fresh);
    else await viewHome(fresh);
  } catch (err) {
    fresh.append(h("p", { class: "empty" }, err.message));
  }
  root.replaceChildren(fresh);
}

async function boot() {
  $("#lang").addEventListener("change", (e) => { setLang(e.target.value); route(); });
  setLang(state.lang);
  try {
    state.config = await api("/api/config");
  } catch {
    state.config = { speech: false, speech_message: "Server not reachable", second_asr: "none", llm: false, version: "-" };
  }
  setBanner();
  window.addEventListener("hashchange", route);
  route();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
}

boot();
