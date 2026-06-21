const statusElement = document.querySelector("#status");
const checkedElement = document.querySelector("#checked");

const dateFormatter = new Intl.DateTimeFormat("ru-RU", {
  dateStyle: "long",
  timeStyle: "medium",
  timeZone: "Europe/Moscow",
});

function render(data) {
  statusElement.classList.remove("yes", "no");

  if (data.released === true) {
    statusElement.textContent = "да";
    statusElement.classList.add("yes");
  } else if (data.released === false) {
    statusElement.textContent = "нет";
    statusElement.classList.add("no");
  } else {
    statusElement.textContent = "—";
  }

  if (data.checked_at) {
    checkedElement.textContent = `Последняя проверка: ${dateFormatter.format(new Date(data.checked_at))} МСК`;
  } else if (data.error) {
    checkedElement.textContent = "Последняя проверка: источник недоступен";
  } else {
    checkedElement.textContent = "Последняя проверка: ещё не выполнялась";
  }
}

async function refresh() {
  try {
    const response = await fetch("/api/status", { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    render(await response.json());
  } catch {
    checkedElement.textContent = "Не удалось получить статус";
  }
}

refresh();
setInterval(refresh, 30_000);
