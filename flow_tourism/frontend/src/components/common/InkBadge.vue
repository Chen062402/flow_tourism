<template>
  <span class="ink-badge" :style="style">{{ text }}</span>
</template>

<script setup>
const props = defineProps({
  text: { type: String, required: true },
  color: { type: String, default: "var(--bamboo)" }
});

const style = {
  color: props.color,
  borderColor: props.color,
  background: "rgba(0,0,0,0.02)"
};
</script>
