<template>
  <div class="ink-container">
    <InkHeader title="景区管理员中枢" subtitle="实时监控 · 预测分析 · 智能调度" />
    <div class="ink-layout">
      <nav class="ink-nav">
        <router-link to="/admin/dashboard">仪表盘</router-link>
        <router-link to="/admin/realtime">实时客流</router-link>
        <router-link to="/admin/predict">预测与调度</router-link>
        <router-link to="/admin/entries">入口管理</router-link>
        <router-link to="/admin/records">入园记录</router-link>
      </nav>
      <main class="ink-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import InkHeader from "@/components/common/InkHeader.vue";
</script>
