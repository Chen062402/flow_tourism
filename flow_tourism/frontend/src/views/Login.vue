<template>
  <div class="login-page">
    <div class="login-card">
      <div class="system-title">景区流量预测与调度系统</div>
      <h2>系统登录</h2>
      <el-form :model="form" label-width="90px">
        <el-form-item label="角色">
          <el-select v-model="role" placeholder="请选择">
            <el-option label="游客" value="visitor" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>

        <template v-if="role === 'admin'">
          <el-form-item label="账号">
            <el-input v-model="form.username" placeholder="admin" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input v-model="form.password" type="password" />
          </el-form-item>
        </template>

        <template v-else>
          <el-form-item label="昵称">
            <el-input v-model="form.visitorName" placeholder="游客">
              <template #suffix>
                <el-icon class="dice" @click="randomizeName">
                  <Refresh />
                </el-icon>
              </template>
            </el-input>
          </el-form-item>
        </template>

        <div class="button-row">
          <el-button class="ink-button login-button" :class="{ admin: role === 'admin' }" @click="handleLogin">
            登录进入
          </el-button>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { Refresh } from "@element-plus/icons-vue";
import { adminLogin, visitorLogin } from "@/api/auth";
import { useUserStore } from "@/store/user";

const router = useRouter();
const store = useUserStore();
const role = ref("visitor");
const form = reactive({
  username: "admin",
  password: "admin123",
  visitorName: "游客",
  deviceId: ""
});

const namePool = ["清岚", "竹影", "听泉", "临风", "山色", "归舟", "若水", "明溪"];

const randomizeName = () => {
  const index = Math.floor(Math.random() * namePool.length);
  form.visitorName = namePool[index];
};

const ensureDeviceId = () => {
  if (form.deviceId) return form.deviceId;
  const seed = Math.random().toString(36).slice(2, 8).toUpperCase();
  form.deviceId = `DEVICE-${seed}`;
  return form.deviceId;
};

const handleLogin = async () => {
  try {
    if (role.value === "admin") {
      const res = await adminLogin({ username: form.username, password: form.password });
      store.setSession({ token: res.data?.access_token, role: "admin", name: res.data?.admin_name });
      router.push("/admin/dashboard");
      return;
    }
    router.push("/visitor/login");
  } catch (error) {
    store.clearSession();
    ElMessage.error("登录失败");
  }
};
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-image: url("/login-bg.png");
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
  position: relative;
}

.login-page::after {
  content: "";
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, rgba(245, 242, 235, 0.85), rgba(245, 242, 235, 0.6));
  z-index: 0;
  pointer-events: none;
}

.login-card {
  width: 380px;
  min-height: 280px;
  padding: 20px;
  background: rgba(245, 242, 235, 0.95);
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: 0 20px 40px rgba(40, 40, 40, 0.15);
  position: relative;
  z-index: 1;
}

h2 {
  margin-top: 0;
  text-align: center;
}

.system-title {
  text-align: center;
  font-family: "FangSong", "Songti SC", serif;
  font-size: 22px;
  font-weight: 700;
  color: #2d5b79;
  margin-bottom: 12px;
}

.button-row {
  display: flex;
  justify-content: center;
}

.el-form-item {
  margin-bottom: 15px;
}

.login-button {
  margin-top: 10px;
}

.dice {
  cursor: pointer;
  color: var(--ink-blue);
}
</style>
