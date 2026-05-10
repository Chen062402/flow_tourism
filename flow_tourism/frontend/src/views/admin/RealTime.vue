<template>
  <div class="ink-grid">
    <InkCard>
      <InkSection title="预测 vs 实际">
        <div ref="compareChart" class="chart"></div>
      </InkSection>
    </InkCard>
    <InkCard>
      <InkSection title="天气与流量关系">
        <div ref="weatherChart" class="chart"></div>
      </InkSection>
    </InkCard>
    <InkCard>
      <InkSection title="温度与流量相关性">
        <div ref="tempChart" class="chart"></div>
      </InkSection>
    </InkCard>
    <InkCard>
      <InkSection title="流量趋势分析">
        <div ref="trendChart" class="chart"></div>
      </InkSection>
    </InkCard>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from "vue";
import * as echarts from "echarts";
import { adminRealTime } from "@/api/admin";
import { startPolling } from "@/utils/polling";
import InkCard from "@/components/common/InkCard.vue";
import InkSection from "@/components/common/InkSection.vue";

const compareChart = ref(null);
const weatherChart = ref(null);
const tempChart = ref(null);
const trendChart = ref(null);
let compareInstance;
let weatherInstance;
let tempInstance;
let trendInstance;
let stopPolling;

const CHART_FONT_SIZE = 14;
const CHART_TITLE_FONT_SIZE = 16;

const renderCompare = (rows) => {
  const hasData = rows.some((item) => item.predicted || item.actual);
  compareInstance.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: hasData ? "" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    legend: { top: 8, textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    xAxis: { type: "category", data: rows.map((r) => r.date), axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [
      {
        name: "预测",
        type: "line",
        data: hasData ? rows.map((r) => r.predicted) : [],
        lineStyle: { color: "#2D5B79" },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => (value == null ? "" : Math.round(value)) }
      },
      {
        name: "实际",
        type: "line",
        data: hasData ? rows.map((r) => r.actual) : [],
        lineStyle: { color: "#4A7C59" },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => (value == null ? "" : Math.round(value)) }
      }
    ]
  });
};

const renderWeather = (rows) => {
  const hasData = rows.some((item) => item.value);
  weatherInstance.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: hasData ? "" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    xAxis: { type: "category", data: rows.map((r) => r.condition), axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [
      {
        type: "bar",
        data: hasData ? rows.map((r) => r.value) : [],
        itemStyle: { color: "#C17C56" },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) }
      }
    ]
  });
};

const renderTemp = (rows) => {
  const hasData = rows.some((item) => item.value);
  tempInstance.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: hasData ? "" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    xAxis: { type: "category", data: rows.map((r) => r.label), axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [
      {
        type: "bar",
        data: hasData ? rows.map((r) => r.value) : [],
        itemStyle: { color: "#4A7C59" },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) }
      }
    ]
  });
};

const renderTrend = (rows) => {
  const hasData = rows.some((item) => item.value || item.avg);
  trendInstance.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: hasData ? "" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    legend: { top: 8, textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    xAxis: { type: "category", data: rows.map((r) => r.date), axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [
      {
        name: "日流量",
        type: "line",
        data: hasData ? rows.map((r) => r.value) : [],
        lineStyle: { color: "#2D5B79" },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) }
      },
      {
        name: "7日均值",
        type: "line",
        data: hasData ? rows.map((r) => r.avg) : [],
        lineStyle: { color: "#B8336A", type: "dashed" },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) }
      }
    ]
  });
};

const loadRealTime = async () => {
  try {
    const res = await adminRealTime();
    renderCompare(res.data?.forecast_compare || []);
    renderWeather(res.data?.weather_flow || []);
    renderTemp(res.data?.temp_flow_bins || []);
    renderTrend(res.data?.flow_trend || []);
  } catch (error) {
    renderCompare([]);
    renderWeather([]);
    renderTemp([]);
    renderTrend([]);
  }
};

onMounted(() => {
  compareInstance = echarts.init(compareChart.value);
  weatherInstance = echarts.init(weatherChart.value);
  tempInstance = echarts.init(tempChart.value);
  trendInstance = echarts.init(trendChart.value);
  loadRealTime();
  stopPolling = startPolling(loadRealTime, 60000);
});

onBeforeUnmount(() => {
  if (stopPolling) stopPolling();
  compareInstance?.dispose();
  weatherInstance?.dispose();
  tempInstance?.dispose();
  trendInstance?.dispose();
});
</script>

<style scoped>
.chart {
  height: 360px;
}

.ink-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(360px, 1fr));
  gap: 16px;
}

@media (max-width: 900px) {
  .ink-grid {
    grid-template-columns: 1fr;
  }
}
</style>
