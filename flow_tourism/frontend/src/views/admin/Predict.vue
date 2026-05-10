<template>
  <InkCard>
    <InkSection title="流量预测分析">
      <div class="toolbar">
        <el-date-picker v-model="range" type="daterange" />
        <el-input v-model="modelParam" placeholder="模型参数" />
        <el-button class="ink-button admin" @click="loadPredict">预测分析</el-button>
      </div>
      <div ref="chartRef" class="chart"></div>
      <el-table :data="metrics" size="small">
        <el-table-column prop="metric" label="指标" />
        <el-table-column prop="value" label="数值" />
      </el-table>
    </InkSection>
  </InkCard>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from "vue";
import * as echarts from "echarts";
import { adminPredict } from "@/api/admin";
import InkCard from "@/components/common/InkCard.vue";
import InkSection from "@/components/common/InkSection.vue";

const range = ref([]);
const modelParam = ref("spark_mllib");
const metrics = ref([
  { metric: "MAE", value: "0" },
  { metric: "RMSE", value: "0" },
  { metric: "MAPE", value: "0" }
]);
const chartRef = ref(null);
let chart;

const CHART_FONT_SIZE = 14;
const CHART_TITLE_FONT_SIZE = 16;

const renderChart = (series) => {
  chart.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: series.length ? "" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    xAxis: { type: "category", data: series.map((s) => s.date), axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [
      {
        type: "line",
        smooth: true,
        data: series.map((s) => s.predicted),
        lineStyle: { color: "#2D5B79" },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) },
        areaStyle: { color: "rgba(45, 91, 121, 0.15)" }
      }
    ]
  });
};

const loadPredict = async () => {
  try {
    const res = await adminPredict({
      start_date: range.value?.[0],
      end_date: range.value?.[1],
      model_param: modelParam.value
    });
    renderChart(res.data?.series || []);
    metrics.value = res.data?.metrics || metrics.value;
  } catch (error) {
    renderChart([
      { date: "D1", predicted: 1200 },
      { date: "D2", predicted: 1500 },
      { date: "D3", predicted: 1350 }
    ]);
  }
};

onMounted(() => {
  chart = echarts.init(chartRef.value);
  loadPredict();
});

onBeforeUnmount(() => chart?.dispose());
</script>

<style scoped>
.toolbar {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-bottom: 12px;
}

.chart {
  height: 320px;
  margin-bottom: 16px;
}
</style>
