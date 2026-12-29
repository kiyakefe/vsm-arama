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
  const q = $("input").value.trim(), model = $("select").value;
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

function analysis({means,rows,documents,terms,nnz}) {
  $("#meta").textContent = `${documents} BELGE  /  ${terms} TERİM  /  ${nnz} DOLU HÜCRE  /  %${(100-100*nnz/documents/terms).toFixed(2)} SEYREKLİK`;
  $("#summary").textContent = `${documents} belge · ${rows.length/2} sabit sorgu · İkili alaka etiketleri`;
  const names = {P:"Precision", R:"Recall", AP:"MAP", RR:"MRR"};
  $("#chart").innerHTML = Object.entries(names).map(([key,title])=>
    `<div><h3>${title}@10</h3>${Object.entries(means).map(([m,v],i)=>bar(m,v[key],i?"alt":"")).join("")}</div>`).join("");
  for (let i=0;i<rows.length;i+=2) {
    const a = rows[i], relevant = a.relevant.split(" ");
    const detail = document.createElement("details");
    detail.innerHTML = `<summary>${a.id} · ${escapeText(a.query)}</summary>
      <p>${escapeText(a.intent)} · İlgili belgeler <mark>${escapeText(a.relevant)}</mark></p>
      <div class="scroll"><table><tr><th>Model</th><th>Sıralama</th><th>P</th><th>R</th><th>AP</th><th>RR</th></tr>
      ${rows.slice(i,i+2).map(r=>`<tr><td>${r.model}</td><td>${r.ranking.split(" ").map(n=>relevant.includes(n)?`<mark>${escapeText(n)}</mark>`:escapeText(n)).join(" ")||"—"}</td>
      ${Object.keys(names).map(k=>`<td>${format(r[k])}</td>`).join("")}</tr>`).join("")}</table></div>`;
    $("#cases").append(detail);
  }
}

function show(stats) {
  $("#home").hidden = stats;
  $("#panel").hidden = !stats;
  $("#find").classList.toggle("active",!stats);
  $("#stats").classList.toggle("active",stats);
}
$("#find").onclick = ()=>show(false);
$("#stats").onclick = ()=>show(true);
$("form").onsubmit = e=>{e.preventDefault(); search();};
$("select").onchange = search;
document.querySelectorAll("#examples button").forEach(b=>b.onclick=()=>{
  $("input").value=b.textContent;
  search();
});
show(false);
search();
load("/analysis").then(analysis).catch(e=>$("#summary").textContent=e.message);
