// =========================================================
// The Invisible Progress — page interactions
// 1. hero line (world life expectancy 1990–2021) drawn on load
// 2. sections fade in on scroll
// 3. key numbers count up when they appear
// 4. top bar: active chapter + reading progress
// 5. small world lines for the three areas (vaccination, nutrition, education)
// =========================================================

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// ---------- 1. hero line ----------
// World life expectancy at birth, 1990–2021 (data/processed/dv1/dataset.tsv)
const WORLD_LE = [64.0,64.1,64.3,64.4,64.3,64.9,65.2,65.5,65.7,66.0,66.4,66.8,67.1,67.4,67.7,68.1,
                  68.6,69.0,69.3,69.7,70.1,70.4,70.8,71.1,71.4,71.6,71.9,72.1,72.4,72.6,71.9,70.9];

function drawHero() {
	const box = document.getElementById("hero-chart");
	if (!box) return;
	const W = 820, H = 240, x0 = 70, x1 = 700, yMin = 62, yMax = 74, top = 40, bottom = 200;
	const x = i => x0 + (x1 - x0) * i / (WORLD_LE.length - 1);
	const y = v => bottom - (bottom - top) * (v - yMin) / (yMax - yMin);
	const pts = WORLD_LE.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`);
	const last = WORLD_LE.length - 1;
	const covid = 30; // 2020, start of COVID-19

	box.innerHTML = `
	<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="World life expectancy rose from 64.0 years in 1990 to 70.9 years in 2021">
		<line x1="${x0}" x2="${x1}" y1="${bottom}" y2="${bottom}" stroke="#dedede"/>
		<polyline class="hl-line" points="${pts.join(" ")}"/>
		<circle class="hl-dot" cx="${x(0)}" cy="${y(WORLD_LE[0])}" r="4"/>
		<circle class="hl-dot" cx="${x(last)}" cy="${y(WORLD_LE[last])}" r="4"/>
		<text class="hl-label" x="${x(0)}" y="${bottom + 24}" text-anchor="middle">1990</text>
		<text class="hl-label" x="${x(last)}" y="${bottom + 24}" text-anchor="middle">2021</text>
		<text class="hl-label hl-big" x="${x(0) - 12}" y="${y(WORLD_LE[0]) - 14}" text-anchor="middle">64.0</text>
		<text class="hl-label hl-big" x="${x(last) + 22}" y="${y(WORLD_LE[last]) + 34}" text-anchor="start">70.9</text>
		<text class="hl-label" x="${x(last) + 22}" y="${y(WORLD_LE[last]) + 54}" text-anchor="start">years</text>
		<line class="hl-label hl-covid" x1="${x(covid)}" x2="${x(covid)}" y1="${bottom}" y2="${top - 6}"/>
		<text class="hl-label" x="${x(covid)}" y="${top - 14}" text-anchor="middle">COVID-19</text>
	</svg>`;

	const line = box.querySelector(".hl-line");
	if (reduceMotion) { box.classList.add("drawn"); return; }
	const len = line.getTotalLength();
	line.style.strokeDasharray = len;
	line.style.strokeDashoffset = len;
	line.getBoundingClientRect(); // start the transition from the hidden state
	line.style.transition = "stroke-dashoffset 2.2s cubic-bezier(.45,0,.2,1) .3s";
	line.style.strokeDashoffset = 0;
	box.classList.add("drawn");
}

// ---------- 3. counting numbers ----------
function countUp(el) {
	const to = parseFloat(el.dataset.to);
	const dec = parseInt(el.dataset.decimals || "0", 10);
	const pre = el.dataset.prefix || "", suf = el.dataset.suffix || "";
	const show = v => pre + v.toFixed(dec) + suf;
	if (reduceMotion) { el.textContent = show(to); return; }
	const from = parseFloat(el.dataset.from || "0");
	const t0 = performance.now(), dur = 1400;
	const step = t => {
		const p = Math.min(1, (t - t0) / dur);
		const e = 1 - Math.pow(1 - p, 3); // ease-out
		el.textContent = show(from + (to - from) * e);
		if (p < 1) requestAnimationFrame(step);
	};
	requestAnimationFrame(step);
}

// ---------- 2. reveal + 3. counters, when visible ----------
function watchVisibility() {
	const io = new IntersectionObserver(entries => {
		entries.forEach(en => {
			if (!en.isIntersecting) return;
			en.target.classList.add("visible");
			en.target.querySelectorAll(".count").forEach(countUp);
			io.unobserve(en.target);
		});
	}, { threshold: 0.15 });
	document.querySelectorAll(".reveal").forEach(el => io.observe(el));
}

// ---------- 4. top bar ----------
function watchChapters() {
	const bar = document.getElementById("topbar");
	const progress = document.getElementById("progress");
	const links = [...document.querySelectorAll("#topbar .chapters a")];
	const sections = links.map(a => document.querySelector(a.getAttribute("href")));

	const onScroll = () => {
		const doc = document.documentElement;
		const p = doc.scrollTop / (doc.scrollHeight - doc.clientHeight);
		progress.style.width = (p * 100).toFixed(1) + "%";
		bar.classList.toggle("scrolled", doc.scrollTop > 10);
		let current = -1;
		sections.forEach((s, i) => { if (s && s.getBoundingClientRect().top < window.innerHeight * 0.4) current = i; });
		links.forEach((a, i) => a.classList.toggle("active", i === current));
	};
	window.addEventListener("scroll", onScroll, { passive: true });
	onScroll();
}


// ---------- 5. small lines for the three areas ----------
// data-values: World values, one per year, from data/processed/dv3, dv4, dv5
function drawSparks() {
	document.querySelectorAll(".spark").forEach(el => {
		const v = el.dataset.values.split(",").map(Number);
		const y0 = +el.dataset.start, unit = el.dataset.unit || "";
		const W = 260, H = el.dataset.markMin ? 108 : 90, l = 4, r = 220, t = 14, b = 66;
		const lo = Math.min(...v), hi = Math.max(...v);
		const x = i => l + (r - l) * i / (v.length - 1);
		const y = d => b - (b - t) * (d - lo) / (hi - lo || 1);
		const last = v.length - 1;
		const fmt = d => (Number.isInteger(d) ? d : d.toFixed(1)) + unit;
		el.innerHTML = `
		<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${el.dataset.label}">
			<polyline class="s-line" points="${v.map((d, i) => x(i).toFixed(1) + "," + y(d).toFixed(1)).join(" ")}"/>
			<circle class="s-dot" cx="${x(0)}" cy="${y(v[0])}" r="3"/>
			<circle class="s-dot" cx="${x(last)}" cy="${y(v[last])}" r="3"/>
			<text class="v" x="${x(last) + 8}" y="${y(v[last]) + 5}">${fmt(v[last])}</text>
			<text x="${x(0)}" y="${H - 4}">${y0}</text>
			<text x="${x(last)}" y="${H - 4}" text-anchor="middle">${y0 + last}</text>
			<text class="v" x="${x(0)}" y="${y(v[0]) + (y(v[0]) < 30 ? 18 : -8)}">${fmt(v[0])}</text>
			${el.dataset.markMin ? (() => { const m = v.indexOf(lo); return `
			<circle class="s-dot" cx="${x(m)}" cy="${y(lo)}" r="3"/>
			<text x="${x(m)}" y="${y(lo) + 17}" text-anchor="middle">lowest: ${fmt(lo)} in ${y0 + m}</text>`; })() : ""}
		</svg>`;
	});
}

document.addEventListener("DOMContentLoaded", () => {
	drawSparks();
	drawHero();
	watchVisibility();
	watchChapters();
});
