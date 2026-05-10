<template>
  <div class="login-page">
    <div class="login-card">
      <h2>管理员登录</h2>
      <el-form :model="form" label-width="80px">
        <el-form-item label="账号">
          <el-input v-model="form.username" placeholder="admin" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" />
        </el-form-item>
        <el-button class="ink-button admin" @click="handleLogin">登录</el-button>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { reactive } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { adminLogin } from "@/api/admin";
import { useUserStore } from "@/store/user";

const router = useRouter();
const store = useUserStore();
const form = reactive({ username: "admin", password: "admin123" });

const handleLogin = async () => {
  try {
    const res = await adminLogin(form);
    store.setSession({
      token: res.data?.access_token || "",
      role: "admin",
      name: res.data?.admin_name || ""
    });
    router.push("/admin/dashboard");
  } catch (error) {
    console.error('Login error:', error);
    store.clearSession();
    ElMessage.error(error.message || "登录失败，请检查账号密码");
  }
};
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(circle at top, rgba(45, 91, 121, 0.15), transparent),
    linear-gradient(135deg, rgba(40, 40, 40, 0.08), transparent);
}

.login-card {
  width: 360px;
  padding: 28px;
  background: rgba(245, 242, 235, 0.95);
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: 0 20px 40px rgba(40, 40, 40, 0.15);
}

h2 {
  margin-top: 0;
  text-align: center;
}
</style>
