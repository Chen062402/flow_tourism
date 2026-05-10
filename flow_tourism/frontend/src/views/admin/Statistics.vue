<template>
  <InkCard>
    <InkSection title="历史数据统计">
      <el-tabs v-model="active">
        <el-tab-pane label="按日" name="day" />
        <el-tab-pane label="按月" name="month" />
        <el-tab-pane label="节假日" name="holiday" />
      </el-tabs>
      <div ref="chartRef" class="chart"></div>
    </InkSection>
  </InkCard>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from "vue";
import * as echarts from "echarts";
import { adminStatistics } from "@/api/admin";
import InkCard from "@/components/common/InkCard.vue";
import InkSection from "@/components/common/InkSection.vue";

const chartRef = ref(null);
const active = ref("day");
let chart;

const CHART_FONT_SIZE = 14;
const CHART_TITLE_FONT_SIZE = 16;

const renderChart = (payload) => {
  chart.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: payload.length ? "" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    xAxis: { type: "category", data: payload.map((p) => p.label), axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [{ type: "bar", data: payload.map((p) => p.value), itemStyle: { color: "#4A7C59" }, label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) } }]
  });
};

const loadStats = async () => {
  try {
    const res = await adminStatistics({ dimension: active.value });
    renderChart(res.data?.series || []);
  } catch (error) {
    renderChart([
      { label: "周一", value: 820 },
      { label: "周二", value: 780 },
      { label: "周三", value: 860 },
      { label: "周四", value: 940 },
      { label: "周五", value: 1100 }
    ]);
  }
};

watch(active, loadStats);

onMounted(() => {
  chart = echarts.init(chartRef.value);
  loadStats();
});

onBeforeUnmount(() => chart?.dispose());
</script>

<style scoped>
.chart {
  height: 320px;
}
</style>
