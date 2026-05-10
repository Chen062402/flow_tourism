<template>
  <div class="entries-page">
    <InkCard>
    <InkSection title="景区入口管理">
      <div class="toolbar">
        <el-button class="ink-button admin" @click="openCreate">新增入口</el-button>
      </div>
      <el-table :data="entries" size="small">
        <el-table-column prop="entrance_name" label="入口名称" />
        <el-table-column prop="max_capacity" label="入口容量" />
        <el-table-column prop="status" label="状态">
          <template #default="scope">
            <el-tag :type="scope.row.status === 1 ? 'success' : 'info'">
              {{ scope.row.status === 1 ? "启用" : "停用" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220">
          <template #default="scope">
            <el-button size="small" @click="handleQrcode(scope.row)">生成二维码</el-button>
            <el-button size="small" @click="openEdit(scope.row)">编辑</el-button>
            <el-button size="small" type="danger" @click="confirmRemove(scope.row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </InkSection>
    </InkCard>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="420px">
    <el-form :model="form" label-width="80px">
      <el-form-item label="入口名称">
        <el-input v-model="form.entrance_name" />
      </el-form-item>
      <el-form-item label="入口容量">
        <el-input v-model.number="form.max_capacity" type="number" />
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="form.status">
          <el-option label="启用" :value="1" />
          <el-option label="停用" :value="0" />
        </el-select>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="dialogVisible = false">取消</el-button>
      <el-button class="ink-button admin" @click="saveEntry">保存</el-button>
    </template>
    </el-dialog>

    <el-dialog v-model="qrcodeVisible" title="入口二维码" width="360px">
    <div class="qrcode-panel">
      <div class="qrcode-name">入口：{{ qrcodeName }}</div>
      <div class="qrcode-expire">有效期至：{{ qrcodeExpire }}</div>
      <img v-if="qrcodeImage" :src="qrcodeImage" alt="qrcode" />
    </div>
    <template #footer>
      <el-button class="ink-button admin" @click="qrcodeVisible = false">关闭</el-button>
    </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { reactive, ref, onMounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import QRCode from "qrcode";
import { adminEntries, adminCreateEntry, adminUpdateEntry, adminDeleteEntry, adminGenerateQrcode } from "@/api/admin";
import InkCard from "@/components/common/InkCard.vue";
import InkSection from "@/components/common/InkSection.vue";

const entries = ref([]);
const dialogVisible = ref(false);
const dialogTitle = ref("新增入口");
const currentId = ref(null);
const qrcodeVisible = ref(false);
const qrcodeImage = ref("");
const qrcodeName = ref("");
const qrcodeExpire = ref("");
const form = reactive({
  entrance_name: "",
  max_capacity: 1000,
  status: 1
});

const fetchEntries = async () => {
  try {
    const res = await adminEntries();
    entries.value = res.data?.entries || [];
  } catch (error) {
    entries.value = [];
  }
};

const openCreate = () => {
  dialogTitle.value = "新增入口";
  currentId.value = null;
  form.entrance_name = "";
  form.max_capacity = 1000;
  form.status = 1;
  dialogVisible.value = true;
};

const openEdit = (row) => {
  dialogTitle.value = "编辑入口";
  currentId.value = row.id;
  form.entrance_name = row.entrance_name;
  form.max_capacity = row.max_capacity;
  form.status = row.status;
  dialogVisible.value = true;
};

const saveEntry = async () => {
  try {
    if (currentId.value) {
      await adminUpdateEntry(currentId.value, {
        entrance_name: form.entrance_name,
        max_capacity: form.max_capacity,
        status: form.status
      });
      ElMessage.success("入口已更新");
    } else {
      await adminCreateEntry({
        entrance_name: form.entrance_name,
        max_capacity: form.max_capacity,
        status: form.status
      });
      ElMessage.success("入口已新增");
    }
    dialogVisible.value = false;
    fetchEntries();
  } catch (error) {
    dialogVisible.value = false;
    ElMessage.error("操作失败");
  }
};

const confirmRemove = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除入口"${row.entrance_name}"吗？此操作不可恢复。`,
      '确认删除',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    );
    await removeEntry(row.id);
  } catch (error) {
    // 用户取消删除
  }
};

const removeEntry = async (id) => {
  try {
    await adminDeleteEntry(id);
    fetchEntries();
    ElMessage.success("入口已删除");
  } catch (error) {
    ElMessage.error("删除失败");
  }
};

const handleQrcode = async (row) => {
  if (row.status !== 1) {
    ElMessage.warning("该入口已停用，无法生成二维码");
    return;
  }
  try {
    const res = await adminGenerateQrcode({ entrance_id: row.id });
    const payload = res.data || {};
    if (res.code && res.code !== 0) {
      ElMessage.error(res.msg || "二维码生成失败");
      return;
    }
    if (payload.qr_code_url) {
      qrcodeImage.value = payload.qr_code_url;
    } else {
      qrcodeImage.value = await QRCode.toDataURL(payload.payload || "", {
        width: 180,
        color: { dark: "#282828", light: "#F5F2EB" }
      });
    }
    qrcodeName.value = payload.entrance_name || row.entrance_name;
    qrcodeExpire.value = payload.expire_time || "";
    qrcodeVisible.value = true;
  } catch (error) {
    qrcodeImage.value = "";
    qrcodeVisible.value = false;
    ElMessage.error("二维码生成失败");
  }
};

onMounted(fetchEntries);
</script>

<style scoped>
.toolbar {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 12px;
}

.qrcode-panel {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: center;
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: rgba(245, 242, 235, 0.8);
}

.qrcode-panel img {
  width: 180px;
  height: 180px;
  border: 1px solid var(--border);
}

.qrcode-name,
.qrcode-expire {
  color: #2d5b79;
}
</style>
