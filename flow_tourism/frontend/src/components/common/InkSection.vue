<template>
  <section>
    <div class="ink-section-title">{{ title }}</div>
    <slot />
  </section>
</template>

<script setup>
defineProps({
  title: { type: String, required: true }
});
</script>
