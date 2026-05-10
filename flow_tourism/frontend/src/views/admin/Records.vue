<template>
  <InkCard>
    <InkSection title="入园记录管理">
      <div class="toolbar">
        <el-input v-model="keyword" placeholder="设备/入口/凭证" />
        <el-button class="ink-button admin" @click="loadRecords">查询</el-button>
      </div>
      <el-table :data="records" size="small">
        <el-table-column prop="check_in_id" label="凭证" />
        <el-table-column prop="entry_name" label="入口" />
        <el-table-column prop="device_id" label="游客ID" />
        <el-table-column prop="time" label="时间" />
      </el-table>
    </InkSection>
  </InkCard>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { adminRecords } from "@/api/admin";
import InkCard from "@/components/common/InkCard.vue";
import InkSection from "@/components/common/InkSection.vue";

const keyword = ref("");
const records = ref([]);

const loadRecords = async () => {
  try {
    const res = await adminRecords({ keyword: keyword.value });
    const items = res.data?.records || [];
    records.value = items
      .sort((a, b) => new Date(b.time).getTime() - new Date(a.time).getTime())
      .slice(0, 30);
  } catch (error) {
    records.value = [];
  }
};

onMounted(loadRecords);
</script>

<style scoped>
.toolbar {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
}

</style>
