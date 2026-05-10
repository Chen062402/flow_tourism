<template>
  <InkCard>
    <InkSection title="智能调度建议">
      <el-timeline>
        <el-timeline-item v-for="item in items" :key="item.title" :timestamp="item.priority">
          <strong>{{ item.title }}</strong>
          <p>{{ item.desc }}</p>
          <p class="effect">预期效果：{{ item.effect }}</p>
        </el-timeline-item>
      </el-timeline>
    </InkSection>
  </InkCard>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { adminSchedule } from "@/api/admin";
import InkCard from "@/components/common/InkCard.vue";
import InkSection from "@/components/common/InkSection.vue";

const items = ref([]);

const loadSchedule = async () => {
  try {
    const res = await adminSchedule();
    items.value = res.data?.items || [];
  } catch (error) {
    items.value = [
      { title: "增开入口通道", desc: "高峰时段增加2个检票口", priority: "高", effect: "缓解入口排队 18%" },
      { title: "增加引导员", desc: "竹林步道增派5名引导员", priority: "中", effect: "提高通行效率 12%" }
    ];
  }
};

onMounted(loadSchedule);
</script>

<style scoped>
.effect {
  color: rgba(40, 40, 40, 0.6);
}
</style>
