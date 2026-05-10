<template>
  <InkCard>
    <div class="service-title">景区综合服务</div>
    <el-row :gutter="16" class="service-grid">
      <el-col :xs="24" :sm="24" :md="12" :lg="8">
        <div class="service-card">
          <div class="card-title">入口客流</div>
          <div class="heat-value" :style="{ color: heatColor }">
            {{ totalCount === null ? "暂无数据" : `${totalCount}人` }}
          </div>
          <div class="heat-sub">今日总客流</div>
          <div ref="heatChart" class="mini-chart"></div>
        </div>
      </el-col>
      <el-col :xs="24" :sm="24" :md="12" :lg="8">
        <div class="service-card">
          <div class="card-title">当日客流趋势</div>
          <div ref="recommendChart" class="mini-chart"></div>
          <div class="tips">推荐时段：{{ recommendRange || "--" }}</div>
          
        </div>
      </el-col>
      <el-col :xs="24" :sm="24" :md="12" :lg="8">
        <div class="service-card">
          <div class="card-title">拥堵预警</div>
          <el-select v-model="areaId" placeholder="选择入口" class="area-select" @change="loadWarning">
            <el-option v-for="item in areaOptions" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
          <el-alert
            v-if="warningTitle"
            type="warning"
            :title="warningTitle"
            :description="warningDesc"
            show-icon
          />
          <div class="detail">预计等待：{{ waitTime }} 分钟</div>
          <div class="detail">游览建议：{{ advice || "--" }}</div>
        </div>
      </el-col>
    </el-row>
  </InkCard>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from "vue";
import * as echarts from "echarts";
import { visitorHeat, visitorRecommend, visitorWarning } from "@/api/visitor";
import { startPolling } from "@/utils/polling";
import { useUserStore } from "@/store/user";
import InkCard from "@/components/common/InkCard.vue";

const store = useUserStore();

const heatChart = ref(null);
const recommendChart = ref(null);
let heatInstance;
let recommendInstance;
let stopPolling;
let resizeHandler;

const heatColor = ref("#2d5b79");
const totalCount = ref(0);
const areaOptions = ref([]);
const areaId = ref("");

const recommendRange = ref("");
const peakHour = ref("");
const recommendTip = ref("");

const warningTitle = ref("");
const warningDesc = ref("");
const saturation = ref(0);
const waitTime = ref(0);
const advice = ref("");

const CHART_FONT_SIZE = 14;
const CHART_TITLE_FONT_SIZE = 16;

const renderHeat = (areas) => {
  areaOptions.value = areas.map((item) => ({ id: item.id, name: item.name }));
  if (!areaId.value && areaOptions.value.length) {
    areaId.value = areaOptions.value[0].id;
  }
  const labels = areas.map((item) => item.name);
  const hasData = areas.some((item) => item.count);
  heatInstance.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: hasData ? "" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    grid: { top: 20, left: 40, right: 20, bottom: 40 },
    xAxis: { type: "category", data: labels, axisLabel: { rotate: 20, fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [
      {
        type: "bar",
        data: hasData ? areas.map((item) => item.count || 0) : [],
        itemStyle: { color: "#2D5B79" },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) }
      }
    ]
  });
};

const fetchHeat = async () => {
  try {
    const res = await visitorHeat();
    const areas = res.data?.areas || [];
    totalCount.value = areas.length ? res.data?.total_count || 0 : null;
    renderHeat(areas);
  } catch (error) {
    totalCount.value = null;
    renderHeat([]);
  }
};

const renderRecommend = (series) => {
  if (!series.length) {
    recommendInstance.setOption({
      textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
      title: { text: "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
      xAxis: { type: "category", data: [], axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
      yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
      series: []
    });
    return;
  }
  const peakItem = series.reduce(
    (max, item) => (item.value > max.value ? item : max),
    { time: "", value: -1 }
  );
  const minItem = series.reduce(
    (min, item) => (item.value < min.value ? item : min),
    { time: "", value: Number.MAX_SAFE_INTEGER }
  );
  const recommendHour = minItem.time ? minItem.time.slice(0, 2) : "";
  const recommendStart = recommendHour ? `${recommendHour}:00` : "";
  const recommendEnd = recommendHour ? `${String(Number(recommendHour) + 1).padStart(2, "0")}:00` : "";
  recommendInstance.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: "", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    xAxis: { type: "category", data: series.map((item) => item.time), axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [
      {
        type: "line",
        smooth: true,
        data: series.map((item) => item.value),
        areaStyle: { color: "rgba(74,124,89,0.18)" },
        lineStyle: { color: "#2D5B79" },
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) },
        markPoint: peakItem.time
          ? {
              symbol: "circle",
              symbolSize: 12,
              itemStyle: { color: "#B02A2A" },
              data: [{ name: "高峰", coord: [peakItem.time, peakItem.value] }]
            }
          : undefined,
        markArea: recommendStart
          ? {
              itemStyle: { color: "rgba(74,124,89,0.15)" },
              data: [[{ xAxis: recommendStart }, { xAxis: recommendEnd }]]
            }
          : undefined
      }
    ]
  });
};

const loadRecommend = async () => {
  try {
    const res = await visitorRecommend({ date: new Date().toISOString().slice(0, 10) });
    const payload = res.data || {};
    renderRecommend(payload.series || []);
    recommendRange.value = payload.recommend_range || "";
    peakHour.value = payload.peak_hour || "";
    recommendTip.value = payload.tip || "";
  } catch (error) {
    renderRecommend([]);
    recommendRange.value = "";
    peakHour.value = "";
    recommendTip.value = "";
  }
};

const loadWarning = async () => {
  if (!areaId.value) return;
  try {
    const deviceId = store.visitorDeviceId || "VISITOR-GUEST";
    const res = await visitorWarning({ device_id: deviceId, area_id: areaId.value });
    const payload = res.data || {};
    warningTitle.value = payload.saturation >= 70 ? "区域拥堵预警" : "区域通行正常";
    warningDesc.value = payload.message || "";
    saturation.value = payload.saturation || 0;
    waitTime.value = payload.wait_time || 0;
    advice.value = payload.advice || "";
  } catch (error) {
    warningTitle.value = "";
    warningDesc.value = "";
    saturation.value = 0;
    waitTime.value = 0;
    advice.value = "";
  }
};

const refreshAll = async () => {
  await fetchHeat();
  await loadRecommend();
  await loadWarning();
};

onMounted(() => {
  heatInstance = echarts.init(heatChart.value);
  recommendInstance = echarts.init(recommendChart.value);
  refreshAll();
  stopPolling = startPolling(refreshAll, 60000);
  resizeHandler = () => {
    heatInstance?.resize();
    recommendInstance?.resize();
  };
  window.addEventListener("resize", resizeHandler);
});

onBeforeUnmount(() => {
  if (stopPolling) stopPolling();
  if (resizeHandler) window.removeEventListener("resize", resizeHandler);
  heatInstance?.dispose();
  recommendInstance?.dispose();
});
</script>

<style scoped>
.service-title {
  font-family: "FangSong", "Songti SC", serif;
  font-size: 22px;
  color: #2d5b79;
  margin-bottom: 16px;
  text-align: center;
}

.service-grid {
  min-height: 420px;
  align-items: stretch;
}

.service-card {
  height: 100%;
  min-height: 360px;
  min-width: 280px;
  padding: 16px;
  border: 1px solid #282828;
  border-radius: 12px;
  background: #f5f2eb;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.card-title {
  font-size: 16px;
  font-family: "FangSong", "Songti SC", serif;
  color: #2d5b79;
}

.heat-value {
  font-size: 24px;
  font-weight: 700;
}

.heat-sub {
  color: #2d5b79;
}

.mini-chart {
  flex: 1;
  min-height: 200px;
  width: 100%;
}

.tips,
.detail {
  color: #2d5b79;
}

.area-select {
  width: 100%;
}
</style>
