// Front de l'invitation. Valeurs publiques injectées à la construction (build_args de la fiche) :
//   VITE_API_BASE_URL (adresse publique de l'API), VITE_INVITER_NAME (prénom de l'expéditeur).
const API = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const FROM = import.meta.env.VITE_INVITER_NAME || "Quelqu'un";
const TO = (new URLSearchParams(location.search).get("to") || "").slice(0, 40);
const $ = (id) => document.getElementById(id);
const VIEWS = ["invite", "details", "thanks", "admin"];

function show(name) {
  VIEWS.forEach((v) => { $(v).hidden = v !== name; });
  $("error").textContent = "";
}

async function send(payload) {
  const r = await fetch(`${API}/api/answers`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ invitee: TO, ...payload }),
  });
  if (!r.ok) throw new Error(String(r.status));
}

function fail(e) {
  $("error").textContent = e.message === "429" ? "Trop de tentatives, réessaie dans une minute." : "Oups, l'envoi a échoué. Réessaie dans un instant.";
}

// --- Invitation ---------------------------------------------------------------------------
$("hello").textContent = TO ? `Coucou ${TO} 💌` : "Coucou 💌";
$("from").textContent = `${FROM} a une question pour toi…`;

// Le bouton « Non » joue à cache-cache quelques fois, puis laisse répondre librement (un refus doit rester possible).
const SPOTS = [[8, 70], [68, 14], [18, 20], [72, 74], [44, 6]];
let dodges = 0;
const no = $("no");
function dodge(e) {
  if (dodges >= SPOTS.length) return false;
  e.preventDefault();
  const [x, y] = SPOTS[dodges];
  no.style.position = "fixed"; no.style.left = `${x}%`; no.style.top = `${y}%`;
  dodges += 1;
  if (dodges >= SPOTS.length) no.textContent = "Bon… d'accord, je réponds 🙂";
  return true;
}
no.addEventListener("mouseover", dodge);
no.addEventListener("touchstart", dodge, { passive: false });
no.addEventListener("click", async (e) => {
  if (dodge(e)) return;
  try {
    await send({ answer: "no" });
    $("thanksTitle").textContent = "Merci d'avoir été honnête 🙂";
    $("thanksText").textContent = "Aucun souci, ta réponse a bien été transmise. Belle journée à toi !";
    show("thanks");
  } catch (err) { fail(err); }
});
$("yes").addEventListener("click", () => show("details"));

$("detailsForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const choice = new FormData(e.target).get("choice");
  try {
    await send({ answer: "yes", choice, message: $("message").value.trim() || null });
    $("thanksTitle").textContent = "C'est noté ! 🥰";
    $("thanksText").textContent = `${FROM} va recevoir ta réponse. À très vite !`;
    show("thanks");
  } catch (err) { fail(err); }
});

// --- Espace expéditeur (#admin) : le jeton reste en mémoire, jamais stocké -------------------
function cell(tr, text) { const td = document.createElement("td"); td.textContent = text ?? ""; tr.appendChild(td); }
$("adminForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const r = await fetch(`${API}/api/answers`, { headers: { "X-Admin-Token": $("token").value } });
    if (!r.ok) throw new Error(String(r.status));
    const tbody = document.querySelector("#answers tbody");
    tbody.replaceChildren();
    for (const a of await r.json()) {
      const tr = document.createElement("tr");
      cell(tr, new Date(a.created_at).toLocaleString("fr-FR"));
      cell(tr, a.invitee);
      cell(tr, a.answer === "yes" ? "✅ Oui" : "❌ Non");
      cell(tr, a.choice);
      cell(tr, a.message);
      tbody.appendChild(tr);
    }
    $("error").textContent = tbody.children.length ? "" : "Aucune réponse pour le moment.";
  } catch (err) {
    $("error").textContent = err.message === "401" ? "Jeton invalide." : "Impossible de charger les réponses.";
  }
});

function route() { show(location.hash === "#admin" ? "admin" : "invite"); }
window.addEventListener("hashchange", route);
route();
