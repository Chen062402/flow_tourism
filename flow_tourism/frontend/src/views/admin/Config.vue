<template>
  <InkCard>
    <InkSection title="系统配置">
      <el-form :model="form" label-width="120px">
        <el-form-item label="景区名称">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="预警阈值">
          <el-input-number v-model="form.warning" :min="50" :max="100" />
        </el-form-item>
        <el-form-item label="预测窗口">
          <el-input v-model="form.window" />
        </el-form-item>
        <el-form-item label="管理员角色">
          <el-input v-model="form.roles" />
        </el-form-item>
        <el-button class="ink-button admin" @click="saveConfig">保存</el-button>
      </el-form>
    </InkSection>
  </InkCard>
</template>

<script setup>
import { reactive } from "vue";
import { adminConfig } from "@/api/admin";
import InkCard from "@/components/common/InkCard.vue";
import InkSection from "@/components/common/InkSection.vue";

const form = reactive({
  name: "青岚山谷",
  warning: 70,
  window: "7",
  roles: "super,manager"
});

const saveConfig = async () => {
  try {
    await adminConfig(form);
  } catch (error) {
    // ignore
  }
};
</script>
