<template>
  <div class="visitor-login">
    <div class="login-card">
      <div class="login-title">扫码登录</div>
      <div class="scan-box">
        <div class="scan-frame">
          <img v-if="previewUrl" :src="previewUrl" alt="preview" />
        </div>
        <div class="scan-tip">请上传景区入口二维码图片</div>
      </div>
      <el-upload
        class="upload"
        :show-file-list="false"
        :before-upload="handleUpload"
        accept="image/*"
      >
        <el-button class="ink-button" :loading="decoding">上传二维码</el-button>
      </el-upload>
      <el-button class="ink-button" @click="handleLogin">扫码登录</el-button>
      <div v-if="entranceName" class="login-result">已识别入口：{{ entranceName }}</div>
      <canvas ref="canvasRef" class="hidden-canvas"></canvas>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import jsQR from "jsqr";
import { visitorQrcodeCheckIn } from "@/api/visitor";
import { visitorLogin } from "@/api/auth";
import { useUserStore } from "@/store/user";

const router = useRouter();
const store = useUserStore();
const qrcodePayload = ref("");
const entranceName = ref("");
const previewUrl = ref("");
const decoding = ref(false);
const canvasRef = ref(null);

const ensureDeviceId = () => {
  if (store.visitorDeviceId) return store.visitorDeviceId;
  const seed = Math.random().toString(36).slice(2, 8).toUpperCase();
  return `DEVICE-${seed}`;
};

const handleLogin = async () => {
  if (!qrcodePayload.value) {
    ElMessage.error("请先上传二维码");
    return;
  }
  try {
    const deviceId = ensureDeviceId();
    const scanRes = await visitorQrcodeCheckIn({
      qrcode_payload: qrcodePayload.value,
      device_id: deviceId
    });
    if (scanRes.code !== 0) {
      ElMessage.error(scanRes.msg || "登录失败");
      return;
    }
    entranceName.value = scanRes.data?.entrance_name || "";
    const authRes = await visitorLogin({ name: "游客", device_id: deviceId });
    if (authRes.code !== 0) {
      ElMessage.error(authRes.msg || "登录失败");
      return;
    }
    store.setSession({
      token: authRes.data?.access_token,
      role: "visitor",
      name: "游客",
      deviceId
    });
    router.push("/visitor/service");
  } catch (error) {
    store.clearSession();
    ElMessage.error(error?.message || "登录失败");
  }
};

const handleUpload = async (file) => {
  if (!file.type.startsWith("image/")) {
    ElMessage.error("请上传图片格式的二维码");
    return false;
  }
  decoding.value = true;
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value);
  }
  previewUrl.value = URL.createObjectURL(file);
  try {
    const dataUrl = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
    const image = await new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = reject;
      img.src = dataUrl;
    });
    const canvas = canvasRef.value;
    const context = canvas.getContext("2d");
    canvas.width = image.width;
    canvas.height = image.height;
    context.drawImage(image, 0, 0, image.width, image.height);
    const imageData = context.getImageData(0, 0, canvas.width, canvas.height);
    const code = jsQR(imageData.data, imageData.width, imageData.height);
    if (!code?.data) {
      ElMessage.error("未识别到二维码");
      qrcodePayload.value = "";
      return false;
    }
    qrcodePayload.value = code.data;
    ElMessage.success("二维码识别成功");
  } catch (error) {
    ElMessage.error("二维码识别失败");
    qrcodePayload.value = "";
  } finally {
    decoding.value = false;
  }
  return false;
};
</script>

<style scoped>
.visitor-login {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f2eb;
}

.login-card {
  width: 360px;
  padding: 24px;
  border: 1px solid #282828;
  border-radius: 16px;
  background: #f5f2eb;
  box-shadow: 0 20px 40px rgba(40, 40, 40, 0.12);
  text-align: center;
}

.login-title {
  font-family: "FangSong", "Songti SC", serif;
  font-size: 20px;
  color: #2d5b79;
  margin-bottom: 16px;
}

.scan-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  margin-bottom: 16px;
}

.scan-frame {
  width: 200px;
  height: 200px;
  border: 2px dashed #2d5b79;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.scan-frame img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.scan-tip {
  color: #2d5b79;
  font-size: 14px;
}


.upload {
  margin-bottom: 12px;
}

.login-result {
  margin-top: 12px;
  color: #2d5b79;
}

.hidden-canvas {
  display: none;
}
</style>
