<template>
  <div class="ink-container">
    <InkHeader title="景区游客服务" subtitle="热度 · 推荐 · 预警" />
    <div class="ink-layout">
      <main class="ink-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import InkHeader from "@/components/common/InkHeader.vue";
</script>

<style scoped>
.ink-layout {
  grid-template-columns: 1fr;
}

.ink-content {
  padding: 24px 32px;
}

@media (max-width: 960px) {
  .ink-content {
    padding: 20px;
  }
}
</style>
