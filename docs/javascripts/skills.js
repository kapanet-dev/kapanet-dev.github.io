// SPDX-License-Identifier: AGPL-3.0-only
(() => {
  const list = document.querySelector("#skill-list");
  const search = list.querySelector("input");
  const group = list.querySelector("select");
  const sections = [...list.querySelectorAll("section")];
  function filter() {
    const words = search.value.trim().toLowerCase().split(/\s+/);
    let total = 0;
    for (const section of sections) {
      const label = section.dataset.group;
      let count = 0;
      for (const row of section.querySelectorAll("li")) {
        const text = (label + " " + row.textContent).toLowerCase();
        row.hidden = Boolean(group.value && label !== group.value) ||
          !words.every(word => text.includes(word));
        if (!row.hidden) count++;
      }
      section.hidden = !count;
      section.querySelector("h2").textContent = label + " (" + count + ")";
      total += count;
    }
    list.querySelector("[role=status]").textContent = total ?
      "스킬 " + total + "개" : "일치하는 스킬이 없습니다. 검색어나 분류를 바꿔 보세요.";
  }
  search.addEventListener("input", filter);
  group.addEventListener("change", filter);
  list.querySelector("button").addEventListener("click", () => {
    search.value = group.value = "";
    filter();
    search.focus();
  });
  list.querySelector("[data-controls]").hidden = false;
  filter();
})();
