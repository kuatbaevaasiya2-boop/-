// ИИ монтаж курсы — Telegram бот (Cloudflare Worker)
// Айнымалылар (Settings → Variables and Secrets):
//   BOT_TOKEN  — BotFather берген токен (Secret)
//   KASPI      — Kaspi нөмір мен аты-жөн, мысалы: +7 777 123 45 67 — Асия К.
//   ADMIN_ID   — сіздің Telegram ID (ботқа /id жазып біліңіз)
//   CHANNEL_ID — курс арнасының ID (арнадан бір постты ботқа forward жасап біліңіз)

const PRICE = "4 990 ₸ (12 000 ₸ орнына)";
const INSTA = "@asiya.tg";

const hello = (kaspi) =>
  `Сәлеметсіз бе! 👋\n\nБұл — ИИ монтаж және Claude арқылы видео жасау курсы.\n\nБағасы: ${PRICE}.\n\nТөлеу үшін Kaspi-ге аударыңыз:\n${kaspi}\n\nСосын чектің суретін осында жіберіңіз 👇`;

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const api = (method, body) =>
      fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${method}`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(body),
      }).then((r) => r.json());
    const txt = (s) => new Response(s, { headers: { "content-type": "text/plain; charset=utf-8" } });

    if (!env.BOT_TOKEN) return txt("❌ BOT_TOKEN әлі қойылмаған.");
    const secret = await sha(env.BOT_TOKEN);

    if (url.pathname === "/setup") {
      const r = await api("setWebhook", {
        url: `${url.origin}/hook`,
        secret_token: secret,
        allowed_updates: ["message", "callback_query"],
      });
      return txt(r.ok ? "✅ Бот қосылды! Енді Telegram-да ботқа /start жазыңыз." : "❌ Қате: " + r.description);
    }

    if (url.pathname !== "/hook" || req.method !== "POST" ||
        req.headers.get("x-telegram-bot-api-secret-token") !== secret) return txt("ok");

    try { await handle(await req.json(), env, api); } catch (e) { console.log(e && e.stack); }
    return txt("ok");
  },
};

async function sha(s) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function handle(u, env, api) {
  const admin = String(env.ADMIN_ID || "").trim();
  const kaspi = env.KASPI || "—";

  // Админ «Растау» / «Бас тарту» басты
  if (u.callback_query) {
    const q = u.callback_query;
    const [act, uid] = String(q.data || "").split(":");
    if (String(q.from.id) !== admin || !uid) return api("answerCallbackQuery", { callback_query_id: q.id });
    let note;
    if (act === "ok") {
      const r = await api("createChatInviteLink", { chat_id: env.CHANNEL_ID, member_limit: 1, name: "pay " + uid });
      if (!r.ok) {
        return api("answerCallbackQuery", {
          callback_query_id: q.id, show_alert: true,
          text: "Сілтеме жасалмады. Бот арнада админ ба? CHANNEL_ID дұрыс па?\n" + r.description,
        });
      }
      await api("sendMessage", {
        chat_id: uid,
        text: `✅ Төлеміңіз расталды! Рақмет 🙏\n\nКурс арнасына осы сілтеме арқылы кіріңіз:\n${r.result.invite_link}\n\nСілтеме тек бір адамға жарамды.`,
      });
      note = "✅ Расталды, сілтеме жіберілді";
    } else {
      await api("sendMessage", { chat_id: uid, text: `❌ Төлем расталмады. Сұрағыңыз болса, Instagram: ${INSTA}` });
      note = "❌ Бас тартылды";
    }
    await api("editMessageReplyMarkup", {
      chat_id: q.message.chat.id, message_id: q.message.message_id,
      reply_markup: { inline_keyboard: [[{ text: note, callback_data: "done" }]] },
    });
    return api("answerCallbackQuery", { callback_query_id: q.id, text: note });
  }

  const m = u.message;
  if (!m || m.chat.type !== "private") return;
  const chat = m.chat.id;
  const text = m.text || "";
  const send = (t) => api("sendMessage", { chat_id: chat, text: t });

  if (text.startsWith("/id")) return send(`Сіздің ID: ${m.from.id}`);

  const fwd = (m.forward_origin && m.forward_origin.type === "channel" && m.forward_origin.chat) || m.forward_from_chat;
  if (fwd && String(m.from.id) === admin) return send(`Арнаның ID: ${fwd.id}`);

  if (text.startsWith("/start")) return send(hello(kaspi));

  if (m.photo || m.document) {
    if (!admin) return send("Бот әлі бапталып жатыр, сәл кейінірек жазыңыз 🙏");
    const f = m.from;
    const who = [f.first_name, f.last_name].filter(Boolean).join(" ") + (f.username ? ` (@${f.username})` : "");
    await api("sendMessage", { chat_id: admin, text: `🧾 Жаңа чек\nКімнен: ${who}\nID: ${f.id}` });
    await api("copyMessage", {
      chat_id: admin, from_chat_id: chat, message_id: m.message_id,
      reply_markup: { inline_keyboard: [[
        { text: "✅ Растау", callback_data: `ok:${f.id}` },
        { text: "❌ Бас тарту", callback_data: `no:${f.id}` },
      ]] },
    });
    return send("Рақмет! Чегіңіз тексеруге жіберілді ⏳\nРасталған соң курс сілтемесі осында келеді.");
  }

  return send(`Төлегеннен кейін чектің суретін немесе файлын осында жіберіңіз 👇\n\nKaspi: ${kaspi}`);
}
