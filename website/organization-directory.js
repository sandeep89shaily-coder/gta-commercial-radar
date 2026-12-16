/* Search approved organization research without remote requests or storing queries. */
(function () {
  "use strict";
  const wrap = document.getElementById("org-search-wrap");
  const input = document.getElementById("org-search");
  const status = document.getElementById("org-results");
  if (!wrap || !input || !status) return;
  const groups = Array.from(document.querySelectorAll(".org-group"));
  const norm = s => String(s || "").normalize("NFKD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
  const entries = groups.map(group => ({
    group, name:norm(group.querySelector("summary").textContent),
    records:Array.from(group.querySelectorAll(".org-record")).map(node=>({node, text:norm(node.textContent)}))
  }));
  function render() {
    const terms = norm(input.value).split(/\s+/).filter(Boolean);
    let matched = 0, count = 0;
    entries.forEach(({group,name,records}) => {
      let n = 0;
      records.forEach(({node,text}) => {
        const ok = terms.every(word => (name+" "+text).includes(word));
        node.hidden = !ok;
        if (ok) n++;
      });
      group.hidden = n === 0;
      if(n){matched++;count+=n;}
      if (terms.length) group.open = n > 0;
      else group.open = false;
    });
    status.textContent = matched + " matching organization labels · " + count + " dated briefs.";
  }
  input.addEventListener("input",render);
  wrap.hidden = false;
  render();
})();
