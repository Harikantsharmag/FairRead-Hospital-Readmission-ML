// The page reads fine without this file. It adds the phone-call game, the
// street switch and the falling lamps.
const $ = (id) => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const sleep = (ms) => new Promise((done) => setTimeout(done, calm ? 0 : ms));
const shuffle = (list) => {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
};

/* The phone-call game. Who goes back is drawn at random each round. */
const CALLS = 40, RETURN = 11, FOUND = 7;   // per 100 people, from the test results
const town = $("top");
const houses = [...$("houses").children];
const called = new Set();
let returning, over, round = 0;

function count() {
  const n = called.size, five = Math.floor(n / 5);
  $("tally").innerHTML = '<i class="five" style="--n:5"></i>'.repeat(five) + (n % 5 ? `<i style="--n:${n % 5}"></i>` : "");
  $("left").textContent = CALLS - n;
  $("word").textContent = CALLS - n === 1 ? "call left" : "calls left";
}
function phone(house, on = !called.has(house)) {
  if (over || (on && called.size >= CALLS && !called.has(house))) return;
  on ? called.add(house) : called.delete(house);
  house.classList.toggle("on", on);
  house.ariaPressed = on;
  houses.forEach((h) => h.classList.remove("hint"));
  count();
  if (called.size === CALLS) $("live").textContent = "You have used all 40 calls. Let 30 days pass to see what happens.";
}
function start() {
  round++;
  over = false;
  returning = new Set(shuffle(houses).slice(0, RETURN));
  called.clear();
  town.classList.remove("night");
  houses.forEach((h, i) => {
    h.classList.remove("on", "back");
    h.ariaPressed = "false";
    h.ariaLabel = `House ${i + 1}`;
  });
  houses[innerWidth < 1100 ? 14 : 43].classList.add("hint");
  $("padTitle").textContent = "Your call list";
  $("say").textContent = "Tap a house to phone the person inside. A lit window means you’ve called.";
  $("counting").hidden = $("playing").hidden = false;
  $("done").hidden = true;
  document.querySelectorAll("#playing button").forEach((b) => (b.disabled = false));
  count();
}
function finish(title, text) {
  over = true;
  houses.forEach((h, i) => {
    h.classList.remove("hint");
    const back = returning.has(h);
    h.classList.toggle("back", back);
    h.ariaLabel = `House ${i + 1}${back ? ", went back to hospital" : ""}`;
  });
  town.classList.add("night");
  $("padTitle").textContent = title;
  $("say").textContent = text;
  $("live").textContent = `${title}. ${text}`;
  $("counting").hidden = $("playing").hidden = true;
  $("done").hidden = false;
  $("next").focus({ preventScroll: true });
}

$("houses").onclick = (e) => {
  const house = e.target.closest(".h");
  if (house) phone(house);
};
$("houses").onkeydown = (e) => {
  const row = innerWidth < 1100 ? 10 : 20;
  const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -row, ArrowDown: row }[e.key];
  const from = houses.indexOf(document.activeElement);
  if (!step || from < 0) return;
  e.preventDefault();
  const to = houses[from + step];
  if (!to) return;
  houses[from].tabIndex = -1;
  to.tabIndex = 0;
  to.focus();
};
$("wait30").onclick = () => {
  const n = called.size, found = [...called].filter((h) => returning.has(h)).length;
  if (!n) {
    $("say").textContent = $("live").textContent = "Phone at least one person first. Tap any house.";
    return;
  }
  finish(`You reached ${found} of the 11`, `You made ${n} ${n === 1 ? "call" : "calls"} with nothing to go on, so it came down to luck. With 40 calls, FairRead’s list reaches about 7.`);
};
$("show").onclick = async () => {
  start();
  const now = round;
  document.querySelectorAll("#playing button").forEach((b) => (b.disabled = true));
  $("say").textContent = "FairRead looks at past hospital stays, the diagnosis and where each person went after leaving. Then it picks 40.";
  const others = houses.filter((h) => !returning.has(h));
  for (const house of shuffle([...[...returning].slice(0, FOUND), ...shuffle(others).slice(0, CALLS - FOUND)])) {
    phone(house, true);
    await sleep(70);
    if (now !== round) return;
  }
  await sleep(900);
  if (now === round) finish("FairRead reached 7 of the 11", "The vans show who went back to hospital. Picking 40 people at random reaches only 4 or 5 of them.");
};
$("again").onclick = () => {
  start();
  houses.find((h) => h.tabIndex === 0).focus({ preventScroll: true });
};
$("next").onclick = () => $("later").scrollIntoView({ behavior: calm ? "auto" : "smooth" });
start();

/* One rule for everyone, or a rule for each street. */
let chosen = false;
function rule(each) {
  $("one").ariaPressed = !each;
  $("each").ariaPressed = each;
  document.querySelectorAll("#rows li").forEach((li) => {
    const { one, each: many } = li.dataset;
    li.querySelectorAll(".new").forEach((h) => h.classList.toggle("on", each));
    li.querySelector("b").textContent = each ? many : one;
    li.querySelector("em").textContent = each && many !== one ? `was ${one}` : "";
  });
}
$("one").onclick = () => { chosen = true; rule(false); };
$("each").onclick = () => { chosen = true; rule(true); };
rule(false);

function once(target, threshold, act) {
  new IntersectionObserver(([entry], observer) => {
    if (!entry.isIntersecting) return;
    observer.disconnect();
    act();
  }, { threshold }).observe(target);
}
/* Visitors who only scroll still see the fix. */
once($("rows"), 0.6, async () => {
  await sleep(3500);
  if (!chosen) rule(true);
});

/* Each bright lamp starts at the gap before the fix, then drops to the gap after it. */
if (!calm) {
  $("runs").classList.add("wait");
  once(document.querySelector(".lamps:not([style])").checkVisibility() ? document.querySelector(".lamps.wide") : document.querySelector(".lamps.phone"), 0.55,
    () => $("runs").classList.remove("wait"));
}
