const $ = s => document.querySelector(s);
const format = x => x.toFixed(4).replace(".", ",");
const escapeText = s => s.replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
const bar = (label,x,cls="") => `<div class="bar"><span>${escapeText(label)}</span>
<i><em class="${cls}" style="width:${100*x}%"></em></i>${format(x)}</div>`;

async function load(path) {
  const response = await fetch(path);
  if (!response.ok) throw Error("İstek tamamlanamadı.");
  return response.json();
}

let request = 0;
async function search() {
  const id = ++request;
  const q = $("form input").value.trim(), model = $("form select").value;
  $("#list").replaceChildren();
  $("#weights").replaceChildren();
  $("#unknown").textContent = "";
  $("#model").textContent = model;
  $("#explain").textContent = model === "ltc.ntc"
    ? "Belgede logaritmik TF, sorguda ham TF kullanılır. İki vektöre de IDF uygulanır."
    : "Belgede ham TF kullanılır. Sorguda artırılmış TF ve IDF uygulanır.";
  if (!q) { $("#count").textContent = "Bir arama terimi gir."; return; }
  try {
    const {hits,weights,unknown} = await load("/search?"+new URLSearchParams({q,model}));
    if (id !== request) return;
    $("#count").textContent = hits.length ? "Listelenen belge · "+hits.length : "Eşleşme yok. Başka bir terim dene.";
    $("#weights").innerHTML = Object.entries(weights).sort((a,b)=>b[1]-a[1]).map(([t,x])=>bar(t,x)).join("");
    if (unknown.length) $("#unknown").textContent = "Sözlük dışında kalanlar — "+unknown.join(", ");
    $("#list").innerHTML = hits.map((h,i)=>`<article><div class="line"><code>#${i+1} · B${h.id}</code>
      <b>Kosinüs ${format(h.score)}</b></div><h3>${escapeText(h.title)}</h3><p>${escapeText(h.body)}</p></article>`).join("");
  } catch(e) { if(id === request) $("#count").textContent = e.message; }
}

let current;
const lower = value => value.toLocaleLowerCase("tr-TR");

function renderCases() {
  if (!current) return;
  const {rows, means} = current;
  const key = $("#metric").value;
  const term = lower($("#filter").value.trim());
  const pairs = [];
  const wins = [0, 0, 0];
  for (let i=0; i<rows.length; i+=2) {
    const a = rows[i], b = rows[i+1];
    const delta = a[key] - b[key];
    const winner = delta > 0 ? 0 : delta < 0 ? 1 : 2;
    wins[winner]++;
    if (winner === 2 && $("#different").checked) continue;
    if (!lower(a.query+" "+a.intent).includes(term)) continue;
    pairs.push({a,b,delta,winner});
  }
  $("#wins").textContent = key+"@10 · Tüm sorgularda "+Object.keys(means)
    .map((m,i)=>m+" önde "+wins[i]).join("  /  ")+"  /  Eşit "+wins[2];
  $("#shown").textContent = pairs.length
    ? pairs.length+" sorgu · En büyük puan farkı önce gösterilir. Filtreler deney ortalamalarını değiştirmez."
    : "Eşleşen sorgu yok. Filtreleri değiştirin.";
  $("#cases").replaceChildren();
  pairs.sort((x,y)=>Math.abs(y.delta)-Math.abs(x.delta));
  for (const {a,b,delta,winner} of pairs) {
    const relevant = a.relevant.split(" ");
    const detail = document.createElement("details");
    const label = winner === 2 ? "Eşit" : [a,b][winner].model+" +"+format(Math.abs(delta));
    detail.innerHTML = `<summary>${a.id} · ${escapeText(a.query)} <small>${label}</small></summary>
      <p>${escapeText(a.intent)} · İlgili belgeler <mark>${escapeText(a.relevant)}</mark></p>
      <div class="scroll"><table><tr><th>Model</th><th>Sıralama</th><th>P</th><th>R</th><th>AP</th><th>RR</th></tr>
      ${[a,b].map(r=>`<tr><td>${r.model}</td><td>${r.ranking.split(" ").map(n=>relevant.includes(n)?`<mark>${escapeText(n)}</mark>`:escapeText(n)).join(" ")||"—"}</td>
      ${["P","R","AP","RR"].map(k=>`<td>${format(r[k])}</td>`).join("")}</tr>`).join("")}</table></div>
      <button class="replay">Aramada dene ↗</button>`;
    detail.querySelector("button").onclick = () => {
      $("form input").value = a.query;
      show(false);
      search();
      window.scrollTo(0,0);
    };
    $("#cases").append(detail);
  }
}

function analysis({means,rows,documents,terms,nnz}) {
  $("#meta").textContent = `${documents} BELGE  /  ${terms} TERİM  /  ${nnz} DOLU HÜCRE  /  %${(100-100*nnz/documents/terms).toFixed(2)} SEYREKLİK`;
  $("#summary").textContent = `${documents} belge · ${rows.length/2} sabit sorgu · İkili alaka etiketleri`;
  const names = {P:"Precision", R:"Recall", AP:"MAP", RR:"MRR"};
  $("#chart").innerHTML = Object.entries(names).map(([key,title])=>
    `<div><h3>${title}@10</h3>${Object.entries(means).map(([m,v],i)=>bar(m,v[key],i?"alt":"")).join("")}</div>`).join("");
  renderCases();
}

let version = 0;
async function changeSet() {
  const id = ++version;
  const set = $("#dataset").value;
  current = null;
  $("#filter").value = "";
  $("#different").checked = false;
  for (const name of ["chart","cases","wins","shown"]) $("#"+name).replaceChildren();
  $("#summary").textContent = "Hesaplanıyor…";
  $("#panel a").href = "/results.csv?set="+set;
  try {
    const data = await load("/analysis?set="+set);
    if (id !== version) return;
    current = data;
    analysis(data);
  } catch (e) {
    if (id === version) $("#summary").textContent = e.message;
  }
}
$("#dataset").onchange = changeSet;
$("#metric").onchange = renderCases;
$("#filter").oninput = renderCases;
$("#different").onchange = renderCases;

function show(stats) {
  $("#home").hidden = stats;
  $("#panel").hidden = !stats;
  $("#find").classList.toggle("active",!stats);
  $("#stats").classList.toggle("active",stats);
}
$("#find").onclick = ()=>show(false);
$("#stats").onclick = ()=>show(true);
$("form").onsubmit = e=>{e.preventDefault(); search();};
$("form select").onchange = search;
document.querySelectorAll("#examples button").forEach(b=>b.onclick=()=>{
  $("form input").value=b.textContent;
  search();
});
show(false);
search();
changeSet();
