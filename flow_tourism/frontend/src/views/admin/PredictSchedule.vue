<template>
  <InkCard>
    <InkSection title="预测与调度">
      <el-row :gutter="16">
        <el-col :span="14">
          <div class="toolbar">
            <el-date-picker
              v-model="startDate"
              type="date"
              placeholder="起始日期"
              :disabled-date="disableStartDate"
            />
            <el-date-picker
              v-model="endDate"
              type="date"
              placeholder="结束日期"
              :disabled-date="disableEndDate"
            />
            <el-button class="ink-button admin" :loading="predictLoading" @click="loadPredict">
              预测分析
            </el-button>
          </div>
          <div ref="predictChart" class="chart"></div>
          <div ref="compareChart" class="chart small"></div>
          <el-table :data="displayRecords" size="small">
            <el-table-column prop="forecast_date" label="预测日期" />
            <el-table-column prop="forecast_value" label="预测值（人次）" />
            <el-table-column prop="actual_value_display" label="实际值（人次）" />
            <el-table-column prop="error_rate_display" label="误差率" />
            <el-table-column label="建议">
              <template #default="scope">
                <el-button size="small" @click="generateSuggestions(scope.row)">生成建议</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-table :data="metrics" size="small" class="metrics">
            <el-table-column prop="metric" label="指标" />
            <el-table-column prop="value" label="数值" />
          </el-table>
        </el-col>
        <el-col :span="10">
          <div class="schedule-panel">
            <div class="schedule-title">调度建议</div>
            <div class="suggestion-toolbar">
              <el-select v-model="level" placeholder="级别筛选" class="priority-filter" @change="loadSuggestions">
                <el-option label="全部" value="" />
                <el-option label="高" value="高" />
                <el-option label="中" value="中" />
                <el-option label="低" value="低" />
              </el-select>
              <el-button size="small" @click="openCreateDialog">新增建议</el-button>
            </div>
            <el-timeline v-loading="suggestionLoading">
              <el-timeline-item
                v-for="item in suggestions"
                :key="item.id"
                :timestamp="`${item.target_date} | 级别 ${item.suggestion_level}`"
              >
                <el-tag :type="levelTagType(item.suggestion_level)">{{ item.suggestion_level }}</el-tag>
                <p>{{ item.suggestion_content }}</p>
                <p class="effect">状态：{{ statusText(item.status) }}</p>
                <p v-if="item.execute_time" class="effect">执行时间：{{ item.execute_time }}</p>
                <div v-if="item.status === 0" class="actions">
                  <el-button size="small" type="success" @click="updateSuggestion(item, 1)">
                    执行
                  </el-button>
                  <el-button size="small" type="danger" @click="updateSuggestion(item, 2)">
                    作废
                  </el-button>
                </div>
                <div class="actions">
                  <el-button size="small" @click="openEditDialog(item)">编辑</el-button>
                  <el-button size="small" type="danger" @click="removeSuggestion(item)">
                    删除
                  </el-button>
                </div>
              </el-timeline-item>
            </el-timeline>
            <el-empty v-if="!suggestionLoading && !suggestions.length" description="暂无调度建议" />
          </div>
        </el-col>
      </el-row>
    </InkSection>
  </InkCard>

  <el-dialog v-model="dialogVisible" :title="dialogTitle" width="520px">
    <el-form label-width="90px">
      <el-form-item label="日期">
        <el-date-picker v-model="formDate" type="date" :disabled-date="disableStartDate" />
      </el-form-item>
      <el-form-item label="级别">
        <el-select v-model="formLevel" placeholder="请选择">
          <el-option label="高" value="高" />
          <el-option label="中" value="中" />
          <el-option label="低" value="低" />
        </el-select>
      </el-form-item>
      <el-form-item label="内容">
        <el-input v-model="formText" type="textarea" :rows="4" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="dialogVisible = false">取消</el-button>
      <el-button type="primary" @click="submitSuggestion">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, computed, watch } from "vue";
import * as echarts from "echarts";
import {
  adminPredictSnapshot,
  adminPredictCompare,
  adminDispatchSuggestions,
  adminDispatchSuggestionCreate,
  adminDispatchSuggestionDelete,
  adminDispatchSuggestionList,
  adminDispatchSuggestionUpdate
} from "@/api/admin";
import InkCard from "@/components/common/InkCard.vue";
import InkSection from "@/components/common/InkSection.vue";

const startDate = ref(null);
const endDate = ref(null);
const modelParam = ref("spark");
const metrics = ref([]);
const records = ref([]);
const suggestions = ref([]);
const level = ref("");
const predictLoading = ref(false);
const suggestionLoading = ref(false);
const predictChart = ref(null);
const compareChart = ref(null);
const dialogVisible = ref(false);
const dialogMode = ref("create");
const formDate = ref(null);
const formLevel = ref("中");
const formText = ref("");
let predictInstance;
let compareInstance;

const CHART_FONT_SIZE = 14;
const CHART_TITLE_FONT_SIZE = 16;

const dialogTitle = computed(() => (dialogMode.value === "edit" ? "编辑建议" : "新增建议"));

const renderPredict = (series) => {
  predictInstance.setOption({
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

const renderCompare = (series) => {
  const chartDates = series.map((item) => item.date);
  const predictedValues = series.map((item) => item.predicted);
  const actualValues = series.map((item) => item.actual);
  compareInstance.setOption({
    textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 },
    title: { text: series.length ? "" : "暂无数据", left: "center", textStyle: { fontSize: CHART_TITLE_FONT_SIZE, fontWeight: 700 } },
    tooltip: { trigger: "axis", textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    legend: { top: 8, textStyle: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    xAxis: { type: "category", data: chartDates, axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    yAxis: { type: "value", axisLabel: { fontSize: CHART_FONT_SIZE, fontWeight: 700 } },
    series: [
      {
        name: "预测",
        type: "line",
        data: predictedValues,
        lineStyle: { color: "#2D5B79" },
        smooth: true,
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) }
      },
      {
        name: "实际",
        type: "line",
        data: actualValues,
        lineStyle: { color: "#4A7C59" },
        smooth: true,
        label: { show: true, fontSize: CHART_FONT_SIZE, fontWeight: 700, formatter: ({ value }) => Math.round(value) }
      }
    ]
  });
};

const formatDate = (value) => {
  if (!value) return undefined;
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) return undefined;
  return date.toISOString().slice(0, 10);
};

const loadPredict = async () => {
  predictLoading.value = true;
  try {
    await loadSnapshot();
    await loadCompare();
  } finally {
    predictLoading.value = false;
  }
};

const loadSnapshot = async () => {
  try {
    const res = await adminPredictSnapshot({
      start_date: formatDate(startDate.value),
      end_date: formatDate(endDate.value)
    });
    const payload = res.data || {};
    renderPredict(payload.series || []);
    metrics.value = payload.metrics || [];
    records.value = payload.records || [];
  } catch (error) {
    renderPredict([]);
    metrics.value = [];
    records.value = [];
  }
};

const loadCompare = async () => {
  try {
    const res = await adminPredictCompare({});
    renderCompare(res.data?.series || []);
  } catch (error) {
    renderCompare([]);
  }
};

const loadSuggestions = async () => {
  suggestionLoading.value = true;
  try {
    const res = await adminDispatchSuggestionList({
      start_date: formatDate(startDate.value),
      end_date: formatDate(endDate.value),
      level: level.value || undefined
    });
    suggestions.value = res.data?.items || [];
  } catch (error) {
    suggestions.value = [];
  } finally {
    suggestionLoading.value = false;
  }
};

const generateSuggestions = async (record) => {
  const targetDate = record?.forecast_date;
  if (!targetDate) return;
  suggestionLoading.value = true;
  try {
    const res = await adminDispatchSuggestions({ target_date: targetDate });
    // 点击某一天时，仅展示该日期刚生成的建议
    suggestions.value = res.data?.items || [];
  } catch (error) {
    // ignore
  } finally {
    suggestionLoading.value = false;
  }
};


const updateSuggestion = async (item, status) => {
  if (!item?.id) return;
  try {
    await adminDispatchSuggestionUpdate(item.id, { status });
    await loadSuggestions();
  } catch (error) {
    // ignore
  }
};

const openCreateDialog = () => {
  dialogMode.value = "create";
  formDate.value = startDate.value || null;
  formLevel.value = "中";
  formText.value = "";
  dialogVisible.value = true;
};

const openEditDialog = (item) => {
  dialogMode.value = "edit";
  formDate.value = item?.target_date ? new Date(item.target_date) : null;
  formLevel.value = item?.suggestion_level || "中";
  formText.value = item?.suggestion_content || "";
  dialogVisible.value = true;
  selectedSuggestionId.value = item?.id || null;
};

const selectedSuggestionId = ref(null);

const submitSuggestion = async () => {
  const payload = {
    target_date: formatDate(formDate.value),
    suggestion_text: formText.value.trim(),
    suggestion_level: formLevel.value
  };
  if (!payload.target_date || !payload.suggestion_text || !payload.suggestion_level) return;
  try {
    if (dialogMode.value === "edit" && selectedSuggestionId.value) {
      await adminDispatchSuggestionUpdate(selectedSuggestionId.value, payload);
    } else {
      await adminDispatchSuggestionCreate(payload);
    }
    dialogVisible.value = false;
    selectedSuggestionId.value = null;
    await loadSuggestions();
  } catch (error) {
    // ignore
  }
};

const removeSuggestion = async (item) => {
  if (!item?.id) return;
  try {
    await adminDispatchSuggestionDelete(item.id);
    await loadSuggestions();
  } catch (error) {
    // ignore
  }
};

const statusText = (value) => {
  if (value === 1) return "已执行";
  if (value === 2) return "作废";
  return "未执行";
};

const levelTagType = (value) => {
  if (value === "高") return "danger";
  if (value === "中") return "warning";
  return "info";
};

const today = () => {
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth(), now.getDate());
};

const tomorrow = () => {
  const base = today();
  base.setDate(base.getDate() + 1);
  return base;
};

const maxDate = () => {
  const base = today();
  base.setDate(base.getDate() + 10);
  return base;
};

const normalizeRange = () => {
  const minDate = tomorrow();
  const maxAllowed = maxDate();
  if (!startDate.value) startDate.value = minDate;
  if (!endDate.value) {
    const end = new Date(startDate.value);
    end.setDate(end.getDate() + 6);
    endDate.value = end;
  }
  if (startDate.value < minDate) startDate.value = minDate;
  if (endDate.value > maxAllowed) endDate.value = maxAllowed;
  if (endDate.value < startDate.value) endDate.value = new Date(startDate.value);
};

const disableStartDate = (value) => {
  if (!value) return false;
  return value < tomorrow() || value > maxDate();
};

const disableEndDate = (value) => {
  if (!value) return false;
  if (value < tomorrow() || value > maxDate()) return true;
  if (startDate.value && value < startDate.value) return true;
  return false;
};

const displayRecords = computed(() => {
  const baseToday = today();
  return (records.value || []).map((item) => {
    const recordDate = new Date(item.forecast_date);
    const isPast = recordDate < baseToday;
    const errorRate = isPast && item.actual_value > 0
      ? `${(item.error_rate * 100).toFixed(1)}%`
      : "-";
    return {
      ...item,
      actual_value_display: isPast ? item.actual_value : "-",
      error_rate_display: errorRate
    };
  });
});

onMounted(() => {
  normalizeRange();
  predictInstance = echarts.init(predictChart.value);
  compareInstance = echarts.init(compareChart.value);
  loadSnapshot();
  loadCompare();
});

watch([startDate, endDate], () => {
  normalizeRange();
  suggestions.value = [];
});

onBeforeUnmount(() => {
  predictInstance?.dispose();
  compareInstance?.dispose();
});
</script>

<style scoped>
.toolbar {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-bottom: 12px;
}


.chart {
  height: 260px;
  margin-bottom: 16px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: #f5f2eb;
}

.chart.small {
  height: 220px;
}

.schedule-panel {
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 12px;
  background: rgba(245, 242, 235, 0.9);
}

.schedule-title {
  font-size: 16px;
  margin-bottom: 12px;
}

.suggestion-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.priority-filter {
  width: 140px;
  margin-bottom: 12px;
}

.effect {
  color: rgba(40, 40, 40, 0.6);
}

.actions {
  margin-top: 6px;
  display: flex;
  gap: 8px;
}

.metrics {
  margin-top: 10px;
}
</style>
