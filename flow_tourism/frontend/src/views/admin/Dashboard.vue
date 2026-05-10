<template>
  <InkCard>
    <div class="cards-grid">
      <el-card class="ink-card">
        <div class="card-title">今日累计入园</div>
        <div class="card-value">{{ formatCount(cards.today_total) }}</div>
       
      </el-card>
      <el-card class="ink-card">
        <div class="card-title">明日预测</div>
        <div class="card-value">{{ formatCount(cards.tomorrow_forecast) }}</div>
       
      </el-card>
      <el-card class="ink-card">
        <div class="card-title">本周平均</div>
        <div class="card-value">{{ formatCount(cards.week_avg) }}</div>
        
      </el-card>
      <el-card class="ink-card">
        <div class="card-title">最佳旅游天气</div>
        <div class="card-value best">{{ cards.best_weather_days.join("、") || "--" }}</div>
        <div class="card-sub">天气：{{ cards.today_weather || "--" }}</div>
      </el-card>
      
    </div>
    <div class="toolbar">
      <span class="ink-section-title">仪表盘趋势</span>
      <el-radio-group v-model="dimension" size="small" @change="loadDashboard">
        <el-radio-button label="day">日</el-radio-button>
        <el-radio-button label="week">周</el-radio-button>
        <el-radio-button label="month">月</el-radio-button>
      </el-radio-group>
    </div>
    <div class="charts-grid">
      <div ref="lineChart" class="chart"></div>
      <div ref="pieChart" class="chart"></div>
      <div ref="barChart" class="chart"></div>
    </div>
    <div class="stats-panel">
      <div class="stats-header">
        <span class="ink-section-title">历史数据统计</span>
        <el-tabs v-model="statsDimension" @tab-change="loadStatistics">
          <el-tab-pane label="按日" name="day" />
          <el-tab-pane label="按月" name="month" />
          <el-tab-pane label="节假日" name="holiday" />
        </el-tabs>
      </div>
      <div ref="statsChart" class="chart"></div>
    </div>
  </InkCard>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from "vue";
import * as echarts from "echarts";
import { adminDashboard, adminDashboardStats, adminStatistics } from "@/api/admin";
import InkCard from "@/components/common/InkCard.vue";

const lineChart = ref(null);
const pieChart = ref(null);
const barChart = ref(null);
const statsChart = ref(null);

let lineInstance;
let pieInstance;
let barInstance;
let statsInstance;

const dimension = ref("day");
const statsDimension = ref("day");
const cards = ref({
  today_total: null,
  tomorrow_forecast: null,
  week_avg: null,
  best_weather_days: [],
  congested_areas: [],
  today_weather: "--",
  tomorrow_weather: "--",
  week_weather: "--",
  congestion_weather: "--"
});

const formatCount = (value) => {
  if (value === null || value === undefined) return "暂无数据";
  return `${value}人`;
};

const CHART_FONT_SIZE = 14;
const CHART_TITLE_FONT_SIZE = 16;

const renderCharts = (payload) => {
  const trend = payload.trend || [];
  const hasTrendData = trend.some((item) => item.today || item.yesterday || item.week_avg);
  const trendLabels = trend.map((t) => t.label || t.hour);
  lineInstance.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: hasTrendData ? "今日/近7日入园人数" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    legend: { top: 28, textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    xAxis: { type: "category", data: trendLabels, axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [
      {
        name: "今日",
        type: "line",
        data: trend.map((t) => t.today),
        smooth: true,
        lineStyle: { color: "#4A7C59" },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) }
      },
      {
        name: "近7日均值",
        type: "line",
        data: trend.map((t) => t.week_avg),
        smooth: true,
        lineStyle: { color: "#2D5B79" },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) }
      }
    ]
  });

  const area = payload.area_distribution || [];
  const hasAreaData = area.some((item) => item.value);
  pieInstance.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: hasAreaData ? "各区域客流分布" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "item", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [
      {
        type: "pie",
        radius: "60%",
        data: hasAreaData ? area : [],
        color: ["#2D5B79", "#C17C56", "#4A7C59", "#B8336A"],
        label: {
          color: "#282828",
          fontSize: CHART_FONT_SIZE,
          fontWeight: 700,
          formatter: (params) => `${params.name}\n${Math.round(params.percent)}% ${Math.round(params.value)} 人`
        }
      }
    ]
  });

  const hourHeat = payload.hour_heat || [];
  const hasHeatData = hourHeat.some((item) => item.value);
  const hourLabels = hourHeat.map((h) => h.label || h.hour);
  barInstance.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: hasHeatData ? "时段客流热度（9-18点）" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    xAxis: { type: "category", data: hourLabels, axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [
      {
        type: "bar",
        data: hasHeatData ? hourHeat.map((h) => h.value) : [],
        itemStyle: {
          color: (params) => (hourHeat[params.dataIndex].saturation >= 80 ? "#B02A2A" : "#4A7C59")
        },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) }
      }
    ]
  });

};

const loadDashboard = async () => {
  try {
    const res = await adminDashboard({});
    cards.value = res.data?.cards || {
      today_total: null,
      tomorrow_forecast: null,
      week_avg: null,
      best_weather_days: [],
      congested_areas: [],
      today_weather: "--",
      tomorrow_weather: "--",
      week_weather: "--",
      congestion_weather: "--"
    };
    const statsRes = await adminDashboardStats({ dimension: dimension.value });
    renderCharts(statsRes.data || {});
  } catch (error) {
    cards.value = {
      today_total: null,
      tomorrow_forecast: null,
      week_avg: null,
      best_weather_days: [],
      congested_areas: [],
      today_weather: "--",
      tomorrow_weather: "--",
      week_weather: "--",
      congestion_weather: "--"
    };
    renderCharts({ trend: [], area_distribution: [], hour_heat: [] });
  }
};

const loadStatistics = async () => {
  try {
    const res = await adminStatistics({ dimension: statsDimension.value });
    const payload = res.data?.series || [];
    const hasStatsData = payload.some((item) => item.value);
    statsInstance.setOption({
      textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
      title: { text: hasStatsData ? "" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
      tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
      xAxis: { type: "category", data: payload.map((p) => p.label), axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
      yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
      series: [
        {
          type: "bar",
          data: hasStatsData ? payload.map((p) => p.value) : [],
          itemStyle: { color: "#4A7C59" },
          label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) }
        }
      ]
    });
  } catch (error) {
    statsInstance.setOption({ xAxis: { type: "category", data: [] }, yAxis: { type: "value" }, series: [] });
  }
};

onMounted(() => {
  lineInstance = echarts.init(lineChart.value);
  pieInstance = echarts.init(pieChart.value);
  barInstance = echarts.init(barChart.value);
  statsInstance = echarts.init(statsChart.value);
  loadDashboard();
  loadStatistics();
});

onBeforeUnmount(() => {
  lineInstance?.dispose();
  pieInstance?.dispose();
  barInstance?.dispose();
  statsInstance?.dispose();
});
</script>

<style scoped>
.cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.ink-card {
  border: 1px solid #282828;
  background: #f5f2eb;
}

.card-title {
  font-family: "FangSong", "Songti SC", serif;
  font-size: 18px;
  font-weight: 700;
  color: #2d5b79;
  margin-bottom: 6px;
}

.card-value {
  font-size: 22px;
  font-weight: 700;
  color: #282828;
}

.card-value.best {
  color: #2f7d4a;
}

.card-value.danger {
  color: #b02a2a;
}

.card-sub {
  margin-top: 4px;
  font-size: 12px;
  color: rgba(40, 40, 40, 0.7);
}

.charts-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 16px;
}

.chart {
  height: 280px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: #f5f2eb;
  padding: 8px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.stats-panel {
  margin-top: 18px;
  padding-top: 8px;
  border-top: 1px solid var(--border);
}

.stats-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
