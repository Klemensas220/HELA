
let token = null;
let user = null;
let expenses = [];
let editingId = null;

const $ = id => document.getElementById(id);
const money = value => Number(value).toFixed(2) + " €";

function showMessage(text, error = false) {
    $("message").textContent = text;
    $("message").className = error ? "warning" : "success";
    $("message").hidden = false;
}

function logout() {
    token = user = null;
    expenses = [];
    resetForm();
    $("dashboard").hidden = true;
    $("loginSection").hidden = false;
    $("password").value = "";
}

async function api(url, method = "GET", body = null) {
    const headers = {"Content-Type": "application/json"};
    if (token) headers.Authorization = `Bearer ${token}`;

    const response = await fetch(url, {
        method, headers,
        body: body === null ? null : JSON.stringify(body)
    });

    const data = await response.json();

    if (!response.ok) {
        if (response.status === 401 && token) {
            logout();
            throw new Error("Sesija baigėsi. Prisijunkite iš naujo.");
        }

        const detail = data.detail;
        throw new Error(Array.isArray(detail)
            ? detail.map(item => item.msg).join("; ")
            : detail || "Užklausos klaida");
    }

    return data;
}

$("loginForm").onsubmit = async event => {
    event.preventDefault();

    try {
        const data = await api("/login", "POST", {
            username: $("username").value,
            password: $("password").value
        });

        token = data.access_token;
        user = await api("/me");

        $("activeUser").textContent =
            `${user.username} | Šeima ${user.client_id === 1 ? "A" : "B"} | ${user.role}`;

        const admin = user.role === "admin";
        for (const id of ["budget", "method", "sensitivity"]) $(id).disabled = !admin;

        $("settingsButton").hidden = !admin;
        $("roleNotice").textContent = admin ? "" : "Nustatymus keisti gali tik administratorius.";

        const methods = await api("/forecast-methods");
        $("method").replaceChildren();

        for (const method of methods) {
            $("method").add(new Option(method.label, method.id));
        }

        await loadData();
        $("loginSection").hidden = true;
        $("dashboard").hidden = false;
        $("password").value = "";
        showMessage("Sėkmingai prisijungėte.");
    } catch (error) {
        logout();
        showMessage(error.message, true);
    }
};

async function loadData() {
    const id = user.client_id;
    expenses = await api(`/expenses/${id}`);
    const analysis = await api(`/analysis/${id}`);
    const forecast = await api(`/forecast/${id}`);
    const anomalies = await api(`/anomalies/${id}`);
    const budget = await api(`/budget/${id}`);
    const settings = await api(`/settings/${id}`);

    $("total").textContent = money(analysis.total);
    $("topCategory").textContent = analysis.top_category || "Nėra";
    $("forecast").textContent = forecast.forecast === null
        ? "Trūksta duomenų" : money(forecast.forecast);
    $("forecastMonth").textContent = forecast.forecast_month || "";
    $("forecastMethod").textContent = forecast.method || forecast.message || "";
    $("forecastWarning").textContent = forecast.warning || "";
    $("forecastWarning").hidden = !forecast.warning;

    $("budget").value = settings.budget;
    $("method").value = settings.forecast_method;
    $("sensitivity").value = settings.sensitivity;

    renderChart("monthly", analysis.monthly);
    renderChart("categories", analysis.by_category, true);
    renderBudget(budget);
    renderMae(forecast);
    renderAnomalies(anomalies.anomalies);
    updateCategories();
    renderExpenses();
}

function updateCategories() {
    const select = $("categoryFilter");
    const previous = select.value;
    select.replaceChildren(new Option("Visos kategorijos", ""));

    const categories = [...new Set(expenses.map(e => e.category))].sort();
    for (const category of categories) select.add(new Option(category, category));
    select.value = categories.includes(previous) ? previous : "";
}

function renderExpenses() {
    const search = $("search").value.toLowerCase();
    const category = $("categoryFilter").value;
    const table = $("expensesTable");
    table.replaceChildren();

    const filtered = expenses.filter(e => {
        const text = `${e.category} ${e.description || ""} ${e.amount} ${e.spent_on}`;
        return (!category || e.category === category) && text.toLowerCase().includes(search);
    });

    $("expenseCount").textContent = `Rodoma ${filtered.length} iš ${expenses.length} išlaidų`;

    for (const e of filtered) {
        const row = table.insertRow();
        for (const value of [e.spent_on.slice(0, 10), e.category, e.description || "–", money(e.amount)]) {
            row.insertCell().textContent = value;
        }

        const actions = row.insertCell();
        const edit = document.createElement("button");
        edit.textContent = "Redaguoti";
        edit.onclick = () => editExpense(e.id);
        actions.appendChild(edit);

        if (user.role === "admin") {
            const remove = document.createElement("button");
            remove.textContent = "Ištrinti";
            remove.className = "danger";
            remove.onclick = () => deleteExpense(e.id);
            actions.appendChild(remove);
        }
    }
}

$("expenseForm").onsubmit = async event => {
    event.preventDefault();
    $("saveButton").disabled = true;

    const data = {
        client_id: user.client_id,
        amount: Number($("amount").value),
        category: $("category").value,
        description: $("description").value,
        spent_on: $("spent_on").value + "T00:00:00"
    };

    try {
        if (editingId === null) await api("/expense", "POST", data);
        else await api(`/expenses/${editingId}`, "PUT", data);
        resetForm();
        await loadData();
        showMessage("Išlaida išsaugota.");
    } catch (error) {
        showMessage(error.message, true);
    } finally {
        $("saveButton").disabled = false;
    }
};

function editExpense(id) {
    const e = expenses.find(item => item.id === id);
    if (!e) return;
    editingId = id;
    $("amount").value = e.amount;
    $("category").value = e.category;
    $("description").value = e.description || "";
    $("spent_on").value = e.spent_on.slice(0, 10);
    $("formTitle").textContent = "Redaguoti išlaidą";
    $("saveButton").textContent = "Išsaugoti";
    $("cancelButton").hidden = false;
    $("expenseForm").scrollIntoView({behavior: "smooth"});
}

async function deleteExpense(id) {
    if (!confirm("Ar tikrai norite ištrinti išlaidą?")) return;
    try {
        await api(`/expenses/${id}?client_id=${user.client_id}`, "DELETE");
        resetForm();
        await loadData();
        showMessage("Išlaida ištrinta.");
    } catch (error) {
        showMessage(error.message, true);
    }
}

function resetForm() {
    editingId = null;
    $("expenseForm").reset();
    $("formTitle").textContent = $("saveButton").textContent = "Pridėti išlaidą";
    $("cancelButton").hidden = true;
    const today = new Date();
    today.setMinutes(today.getMinutes() - today.getTimezoneOffset());
    $("spent_on").max = $("spent_on").value = today.toISOString().slice(0, 10);
}

$("settingsForm").onsubmit = async event => {
    event.preventDefault();
    try {
        await api(`/settings/${user.client_id}`, "PUT", {
            budget: Number($("budget").value),
            forecast_method: $("method").value,
            sensitivity: Number($("sensitivity").value)
        });
        await loadData();
        showMessage("Nustatymai išsaugoti.");
    } catch (error) {
        showMessage(error.message, true);
    }
};

$("search").oninput = renderExpenses;
$("categoryFilter").onchange = renderExpenses;
$("cancelButton").onclick = resetForm;
$("logoutButton").onclick = () => {
    logout();
    $("message").hidden = true;
};
resetForm();
