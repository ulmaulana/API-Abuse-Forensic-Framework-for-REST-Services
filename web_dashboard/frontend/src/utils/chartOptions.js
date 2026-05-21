const COLORS = ["#0F766E", "#C2410C", "#B7791F", "#2563EB", "#6D28D9", "#0891B2", "#BE123C", "#4B5563"];

export const baseText = {
  color: "#65717E",
  fontFamily: "Inter, ui-sans-serif, system-ui",
};

export function donutOption(data = []) {
  return {
    color: ["#0F766E", "#C2410C"],
    tooltip: { trigger: "item" },
    legend: { bottom: 0, textStyle: baseText },
    series: [
      {
        type: "pie",
        radius: ["52%", "74%"],
        center: ["50%", "45%"],
        avoidLabelOverlap: true,
        label: { formatter: "{b}\n{d}%", fontWeight: 700 },
        data,
      },
    ],
  };
}

export function barOption(data = [], horizontal = true) {
  const names = data.map((item) => item.name);
  const values = data.map((item) => item.value);
  return {
    color: ["#0F766E"],
    tooltip: { trigger: "axis" },
    grid: { left: horizontal ? 160 : 45, right: 24, top: 20, bottom: horizontal ? 24 : 80 },
    xAxis: horizontal ? { type: "value", axisLabel: baseText } : { type: "category", data: names, axisLabel: { ...baseText, rotate: 35 } },
    yAxis: horizontal ? { type: "category", data: names.reverse(), axisLabel: baseText } : { type: "value", axisLabel: baseText },
    series: [{ type: "bar", data: horizontal ? values.reverse() : values, barMaxWidth: 22, itemStyle: { borderRadius: 5 } }],
  };
}

export function trendOption(rows = []) {
  return {
    color: ["#17202A", "#C2410C", "#B7791F"],
    tooltip: { trigger: "axis" },
    legend: { top: 0, textStyle: baseText },
    grid: { left: 42, right: 20, top: 44, bottom: 45 },
    xAxis: { type: "category", data: rows.map((row) => shortTime(row.time)), axisLabel: baseText },
    yAxis: { type: "value", axisLabel: baseText },
    series: [
      { name: "Total", type: "line", smooth: true, areaStyle: { opacity: 0.08 }, data: rows.map((row) => row.total) },
      { name: "Abnormal", type: "line", smooth: true, areaStyle: { opacity: 0.12 }, data: rows.map((row) => row.abnormal) },
      { name: "High", type: "line", smooth: true, data: rows.map((row) => row.high) },
    ],
  };
}

export function heatmapOption(payload = {}, title = "Count") {
  return {
    tooltip: {
      position: "top",
      formatter: (params) => `${payload.y?.[params.value[1]] || ""} / ${payload.x?.[params.value[0]] || ""}: ${params.value[2]}`,
    },
    grid: { left: 170, right: 24, top: 24, bottom: 100 },
    xAxis: { type: "category", data: payload.x || [], splitArea: { show: true }, axisLabel: { ...baseText, rotate: 40 } },
    yAxis: { type: "category", data: payload.y || [], splitArea: { show: true }, axisLabel: baseText },
    visualMap: {
      min: 0,
      max: Math.max(...(payload.values || [[0, 0, 0]]).map((item) => item[2]), 1),
      calculable: true,
      orient: "horizontal",
      left: "center",
      bottom: 0,
      inRange: { color: ["#F1F5F9", "#0F766E", "#C2410C"] },
    },
    series: [{ name: title, type: "heatmap", data: payload.values || [], label: { show: false } }],
  };
}

export function graphOption(graph = {}) {
  return {
    color: COLORS,
    tooltip: {},
    legend: [{ data: (graph.categories || []).map((item) => item.name), bottom: 0, textStyle: baseText }],
    series: [
      {
        type: "graph",
        layout: "force",
        data: graph.nodes || [],
        links: graph.links || [],
        categories: graph.categories || [],
        roam: true,
        draggable: true,
        label: { show: true, position: "right", formatter: "{b}", fontSize: 10 },
        force: { repulsion: 120, edgeLength: [40, 130], gravity: 0.06 },
        lineStyle: { color: "source", curveness: 0.12, opacity: 0.45 },
        emphasis: { focus: "adjacency", lineStyle: { width: 3 } },
      },
    ],
  };
}

export function timelineOption(events = []) {
  const severityValue = { informational: 0, low: 1, medium: 2, high: 3, critical: 4 };
  return {
    color: ["#C2410C"],
    tooltip: {
      trigger: "item",
      formatter: (params) => {
        const event = events[params.dataIndex] || {};
        return `${event.timestamp}<br/>${event.label}<br/>${event.endpoint_template}<br/>risk ${event.risk_score ?? "-"}`;
      },
    },
    grid: { left: 70, right: 30, top: 25, bottom: 70 },
    dataZoom: [{ type: "inside" }, { type: "slider", bottom: 20 }],
    xAxis: { type: "category", data: events.map((event) => shortTime(event.timestamp)), axisLabel: { ...baseText, rotate: 25 } },
    yAxis: { type: "value", min: 0, max: 4, axisLabel: { formatter: (value) => ["info", "low", "med", "high", "crit"][value] || "", ...baseText } },
    series: [
      {
        type: "scatter",
        symbolSize: (value) => 8 + Number(value[2] || 0) * 22,
        data: events.map((event, index) => [index, severityValue[event.severity] ?? 0, Number(event.risk_score || 0)]),
      },
    ],
  };
}

export function histogramOption(data = []) {
  return {
    color: ["#2563EB"],
    tooltip: { trigger: "axis" },
    grid: { left: 45, right: 24, top: 20, bottom: 45 },
    xAxis: { type: "category", data: data.map((item) => item.name), axisLabel: baseText },
    yAxis: { type: "value", axisLabel: baseText },
    series: [{ type: "bar", data: data.map((item) => item.value), barMaxWidth: 34, itemStyle: { borderRadius: 5 } }],
  };
}

export function matrixOption(matrix = [], labels = []) {
  const values = [];
  matrix.forEach((row, y) => row.forEach((value, x) => values.push([x, y, value])));
  return heatmapOption({ x: labels, y: labels, values }, "Confusion matrix");
}

export function metricsOption(report = {}) {
  const rows = Object.entries(report).filter(([key, value]) => value && typeof value === "object" && "f1-score" in value);
  return {
    color: ["#0F766E", "#2563EB", "#B7791F"],
    tooltip: { trigger: "axis" },
    legend: { top: 0, textStyle: baseText },
    grid: { left: 165, right: 20, top: 44, bottom: 24 },
    xAxis: { type: "value", max: 1, axisLabel: baseText },
    yAxis: { type: "category", data: rows.map(([label]) => label).reverse(), axisLabel: baseText },
    series: ["precision", "recall", "f1-score"].map((metric) => ({
      name: metric,
      type: "bar",
      data: rows.map(([, value]) => Number(value[metric] || 0)).reverse(),
      barMaxWidth: 12,
    })),
  };
}

function shortTime(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value).slice(11, 19);
  return date.toISOString().slice(11, 19);
}
