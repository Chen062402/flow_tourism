<template>
  <header class="ink-header">
    <div class="ink-title">{{ title }}</div>
    <div v-if="subtitle" class="ink-subtitle">{{ subtitle }}</div>
  </header>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: "" }
});
</script>

<style scoped>
.ink-subtitle {
  font-size: 14px;
  color: rgba(40, 40, 40, 0.7);
  margin-top: 4px;
}
</style>
