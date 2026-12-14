const editions = ["distillation", "industry", "events"];

async function read(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}

function node(tag, value, className) {
  const element = document.createElement(tag);
  element.textContent = value;
  if (className) element.className = className;
  return element;
}

function render(edition, batch) {
  const section = document.getElementById(edition);
  const list = section.querySelector(".feed");
  const events = edition === "events";
  const items = events ? batch.events : batch.news.slice(0, 5);
  const status = batch.demo ? "演示数据" : batch.updatedAt?.slice(0, 10);
  section.querySelector(".status").textContent = status || "";

  if (items.length === 0) {
    list.append(node("li", events ? "本期暂无已核验活动。" : "等待首期发布。"));
    return;
  }
  for (const item of items) {
    const row = node("li", "");
    const heading = node("h3", "");
    if (batch.demo) {
      heading.textContent = item.title;
    } else {
      const link = node("a", item.title);
      const source = new URL(events ? item.sourceUrl : item.url);
      if (["https:", "http:"].includes(source.protocol)) link.href = source.href;
      heading.append(link);
    }
    const detail = events
      ? [eventDate(item.startAt), item.city, item.location, item.organizer].join(" · ")
      : [item.source, ...item.tags].join(" · ");
    row.append(heading, node("p", events ? item.summary : item.summaryZh), node("p", detail, "metadata"));
    if (events && !batch.demo && item.registrationUrl) {
      const url = new URL(item.registrationUrl);
      if (["https:", "http:"].includes(url.protocol)) {
        const link = node("a", "报名", "metadata");
        link.href = url.href;
        row.append(link);
      }
    }
    list.append(row);
  }
}

function eventDate(value) {
  if (value.length === 10) return value;
  return new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai", dateStyle: "medium", timeStyle: "short",
  }).format(new Date(value));
}

read("./site.json").then(({ title, description }) => {
  document.title = title;
  document.getElementById("site-title").textContent = title;
  document.getElementById("site-description").textContent = description;
}).catch(() => {});

for (const edition of editions) {
  read(`./feeds/v1/${edition}.json`).then(batch => render(edition, batch)).catch(() => {
    document.querySelector(`#${edition} .status`).textContent = "暂时无法读取";
  });
}
