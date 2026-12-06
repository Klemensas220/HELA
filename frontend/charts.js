
function renderChart(id, values, category = false) {
    const container = $(id);
    container.replaceChildren();

    const entries = Object.entries(values);

    if (!entries.length) {
        container.textContent = "Nepakanka duomenų.";
        return;
    }

    const maximum = Math.max(...entries.map(item => item[1]), 1);

    for (const [name, amount] of entries) {
        const row = document.createElement("div");
        row.className = "chart-row";

        const label = document.createElement("div");
        label.className = "chart-label";

        const title = document.createElement("span");
        title.textContent = name;

        const value = document.createElement("strong");
        value.textContent = money(amount);

        label.append(title, value);

        const track = document.createElement("div");
        track.className = "chart-track";

        const bar = document.createElement("div");
        bar.className = category ? "chart-bar category-bar" : "chart-bar";

        // Juostos ilgis priklauso nuo didžiausios reikšmės.
        bar.style.width = `${Math.max(0, amount / maximum * 100)}%`;

        track.appendChild(bar);
        row.append(label, track);
        container.appendChild(row);
    }
}


function renderBudget(budget) {
    const available = budget.forecast !== null;
    const over = budget.status === "over_budget";

    $("budgetTotal").textContent = money(budget.budget);
    $("budgetRemaining").textContent = available ? money(budget.remaining) : "–";
    $("budgetOverspending").textContent = available ? money(budget.overspending) : "–";

    $("budgetMonth").textContent = budget.forecast_month
        ? `Prognozuojamas mėnuo: ${budget.forecast_month}`
        : "Prognozei nepakanka duomenų.";

    $("budgetUsage").textContent = available
        ? `Prognozuojamas panaudojimas: ${budget.usage_percent.toFixed(1)} %`
        : "";

    $("budgetProgress").hidden = !available;
    $("budgetProgress").value = available
        ? Math.min(100, budget.usage_percent)
        : 0;

    $("budgetProgress").className = over ? "over" : "";
    $("budgetRemaining").className = over ? "negative" : "";
    $("budgetOverspending").className = over ? "negative" : "";

    $("budgetStatus").textContent = budget.message;
    $("budgetStatus").className = !available ? "" : over ? "warning" : "success";
}


function renderMae(forecast) {
    const container = $("maeResults");
    container.replaceChildren();

    const scores = Object.entries(forecast.mae || {});

    if (!scores.length) {
        container.textContent = "Algoritmų palyginimui reikia bent 6 mėnesių istorijos.";
        return;
    }

    scores.sort((a, b) => a[1] - b[1]);

    for (const [method, error] of scores) {
        const p = document.createElement("p");
        const option = Array.from($("method").options)
            .find(item => item.value === method);

        p.textContent = `${option ? option.textContent : method}: ${money(error)}`;
        container.appendChild(p);
    }

    const info = document.createElement("small");
    info.textContent = `Patikrintų istorinių prognozių: ${forecast.backtest_count}`;
    container.appendChild(info);
}


function renderAnomalies(anomalies) {
    const container = $("anomalies");
    container.replaceChildren();

    if (!anomalies.length) {
        container.textContent = "Anomalijų nenustatyta.";
        return;
    }

    for (const item of anomalies) {
        const p = document.createElement("p");
        p.className = "warning";
        p.textContent = `${item.month}: ${money(item.amount)} | Slenkstis: ${money(item.threshold)}`;
        container.appendChild(p);
    }
}
