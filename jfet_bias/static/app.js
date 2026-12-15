(function () {
  var holder = document.getElementById("chart-data");
  if (!holder || typeof Chart === "undefined") return;

  var data;
  try {
    data = JSON.parse(holder.textContent);
  } catch (err) {
    return;
  }
  if (!data || !data.transfer || !data.output) return;

  var axis = function (title) {
    return {
      title: { display: true, text: title, color: "#334155", font: { size: 11 } },
      grid: { color: "#eef2f7" },
      ticks: { color: "#64748b", font: { size: 10 } }
    };
  };

  var base = {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: false },
    plugins: {
      legend: { labels: { boxWidth: 14, font: { size: 10 }, color: "#334155" } },
      tooltip: {
        callbacks: {
          label: function (item) {
            return item.dataset.label + ": (" + item.parsed.x.toFixed(3) + " V, " + item.parsed.y.toFixed(3) + " mA)";
          }
        }
      }
    }
  };

  var transfer = data.transfer;
  new Chart(document.getElementById("transferChart"), {
    type: "line",
    data: {
      datasets: [
        {
          label: "ID = IDSS(1 − VGS/VP)²",
          data: transfer.curve.map(function (p) { return { x: p[0], y: p[1] }; }),
          borderColor: "#1d4ed8",
          borderWidth: 2,
          pointRadius: 0,
          tension: 0.15
        },
        {
          label: "เส้นไบแอส",
          data: transfer.bias_line.map(function (p) { return { x: p[0], y: p[1] }; }),
          borderColor: "#dc2626",
          borderDash: [6, 4],
          borderWidth: 1.5,
          pointRadius: 0
        },
        {
          label: "จุด Q",
          data: [{ x: transfer.q[0], y: transfer.q[1] }],
          borderColor: "#16a34a",
          backgroundColor: "#16a34a",
          pointRadius: 6,
          showLine: false
        }
      ]
    },
    options: Object.assign({}, base, {
      scales: {
        x: Object.assign(axis("VGS (V)"), { type: "linear", min: transfer.curve[0][0], max: 0.5 }),
        y: Object.assign(axis("ID (mA)"), { type: "linear", min: 0, beginAtZero: true })
      }
    })
  });

  var output = data.output;
  var datasets = output.curves.map(function (curve, index) {
    var colors = ["#1d4ed8", "#0ea5e9", "#7c3aed", "#db2777"];
    return {
      label: curve.label,
      data: curve.points.map(function (p) { return { x: p[0], y: p[1] }; }),
      borderColor: colors[index % colors.length],
      borderWidth: 1.8,
      pointRadius: 0,
      tension: 0.1
    };
  });

  datasets.push({
    label: "DC load line",
    data: output.load_line.map(function (p) { return { x: p[0], y: p[1] }; }),
    borderColor: "#dc2626",
    borderDash: [6, 4],
    borderWidth: 1.5,
    pointRadius: 0
  });

  if (output.vds_sat > 0) {
    datasets.push({
      label: "VDS(sat) ของจุด Q",
      data: [{ x: output.vds_sat, y: 0 }, { x: output.vds_sat, y: data.transfer.idss }],
      borderColor: "#f59e0b",
      borderDash: [2, 3],
      borderWidth: 1.2,
      pointRadius: 0
    });
  }

  datasets.push({
    label: "จุด Q",
    data: [{ x: output.q[0], y: output.q[1] }],
    borderColor: "#16a34a",
    backgroundColor: "#16a34a",
    pointRadius: 6,
    showLine: false
  });

  new Chart(document.getElementById("outputChart"), {
    type: "line",
    data: { datasets: datasets },
    options: Object.assign({}, base, {
      scales: {
        x: Object.assign(axis("VDS (V)"), { type: "linear", min: 0, beginAtZero: true }),
        y: Object.assign(axis("ID (mA)"), { type: "linear", min: 0, beginAtZero: true })
      }
    })
  });
})();
