async function executeQuery() {
    const questionInput = document.getElementById('questionInput');
    const question = questionInput.value.trim();

    if (!question) {
        alert('Please enter a question');
        return;
    }

    showLoading(true);
    hideResults();
    hideError();

    try {
        const response = await fetch('/query', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ question: question })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Query execution failed');
        }

        displayResults(data);
        showResults();
    } catch (error) {
        console.error('Error:', error);
        displayError(error.message);
        showError();
    } finally {
        showLoading(false);
    }
}

function displayResults(data) {
    document.getElementById('originalQuestion').textContent = data.original_question;

    try {
        const intentJson = JSON.parse(data.intent.replace(/```json\n?|\n?```/g, '').trim());
        document.getElementById('intentResult').textContent = JSON.stringify(intentJson, null, 2);
    } catch (e) {
        document.getElementById('intentResult').textContent = data.intent;
    }

    document.getElementById('sqlResult').textContent = data.sql_generated;

    displayTable(data.results);
    document.getElementById('rowCount').textContent = data.row_count;
}

function displayTable(results) {
    const tableHeader = document.getElementById('tableHeader');
    const tableBody = document.getElementById('tableBody');

    tableHeader.innerHTML = '';
    tableBody.innerHTML = '';

    if (results.length === 0) {
        tableBody.innerHTML = '<tr><td colspan="100%">No results found</td></tr>';
        return;
    }

    const columns = Object.keys(results[0]);

    columns.forEach(col => {
        const th = document.createElement('th');
        th.textContent = col;
        tableHeader.appendChild(th);
    });

    results.forEach(row => {
        const tr = document.createElement('tr');
        columns.forEach(col => {
            const td = document.createElement('td');
            const value = row[col];

            if (typeof value === 'number' && value > 1000) {
                td.textContent = value.toLocaleString();
            } else {
                td.textContent = value === null ? 'NULL' : value;
            }

            tr.appendChild(td);
        });
        tableBody.appendChild(tr);
    });
}

function displayError(errorMessage) {
    document.getElementById('errorMessage').textContent = errorMessage;
}

function showLoading(show) {
    const spinner = document.getElementById('loadingSpinner');
    if (show) {
        spinner.classList.remove('hidden');
    } else {
        spinner.classList.add('hidden');
    }
}

function showResults() {
    document.getElementById('resultsSection').classList.remove('hidden');
}

function hideResults() {
    document.getElementById('resultsSection').classList.add('hidden');
}

function showError() {
    document.getElementById('errorSection').classList.remove('hidden');
}

function hideError() {
    document.getElementById('errorSection').classList.add('hidden');
}

function handleKeyPress(event) {
    if (event.key === 'Enter') {
        executeQuery();
    }
}

document.addEventListener('DOMContentLoaded', function() {
    document.getElementById('questionInput').focus();
});