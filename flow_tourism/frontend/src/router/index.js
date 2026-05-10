import { createRouter, createWebHistory } from "vue-router";
import { useUserStore } from "@/store/user";
import VisitorLayout from "@/layouts/VisitorLayout.vue";
import AdminLayout from "@/layouts/AdminLayout.vue";
import Login from "@/views/Login.vue";
import VisitorLogin from "@/views/visitor/VisitorLogin.vue";
import VisitorService from "@/views/visitor/VisitorService.vue";
import Dashboard from "@/views/admin/Dashboard.vue";
import RealTime from "@/views/admin/RealTime.vue";
import PredictSchedule from "@/views/admin/PredictSchedule.vue";
import Entries from "@/views/admin/Entries.vue";
import Records from "@/views/admin/Records.vue";

const routes = [
  {
    path: "/login",
    name: "login",
    component: Login
  },
  {
    path: "/visitor/login",
    name: "visitor-login",
    component: VisitorLogin
  },
  {
    path: "/admin/login",
    redirect: "/login"
  },
  {
    path: "/visitor",
    component: VisitorLayout,
    meta: { requiresAuth: true, role: "visitor" },
    children: [
      { path: "", redirect: "/visitor/service" },
      { path: "service", name: "visitor-service", component: VisitorService }
    ]
  },
  {
    path: "/admin",
    component: AdminLayout,
    meta: { requiresAuth: true, role: "admin" },
    children: [
      { path: "dashboard", name: "dashboard", component: Dashboard },
      { path: "realtime", name: "realtime", component: RealTime },
      { path: "predict", name: "predict", component: PredictSchedule },
      { path: "entries", name: "entries", component: Entries },
      { path: "records", name: "records", component: Records },
      { path: "config", redirect: "/admin/dashboard" }
    ]
  },
  { path: "/", redirect: "/login" },
  { path: "/:pathMatch(.*)*", redirect: "/login" }
];

const router = createRouter({
  history: createWebHistory(),
  routes
});

router.beforeEach((to) => {
  if (!to.meta.requiresAuth) return true;
  const store = useUserStore();
  if (!store.token) return "/login";
  if (to.meta.role && store.role !== to.meta.role) return "/login";
  return true;
});

export default router;
