// The same sources serve the four README variants and local previews.
const query = new URLSearchParams(location.search);
const root = document.documentElement;
root.dataset.theme =
  query.get("theme") ??
  (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
if (query.get("lang") === "zh-CN") {
  root.lang = "zh-CN";
  for (const item of document.querySelectorAll("[data-zh]")) {
    item.textContent = item.dataset.zh;
  }
}
