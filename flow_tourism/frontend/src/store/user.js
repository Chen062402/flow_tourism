import { defineStore } from "pinia";

export const useUserStore = defineStore("user", {
  state: () => ({
    token: localStorage.getItem("token") || "",
    role: localStorage.getItem("role") || "",
    adminName: localStorage.getItem("adminName") || "",
    visitorName: localStorage.getItem("visitorName") || "",
    visitorDeviceId: localStorage.getItem("visitorDeviceId") || "",
    visitor: {
      checkedIn: false,
      checkInId: "",
      location: { areaId: "A1", areaName: "主入口" }
    }
  }),
  actions: {
    setSession({ token, role, name, deviceId }) {
      this.token = token || "";
      this.role = role || "";
      if (role === "admin") {
        this.adminName = name || "";
        localStorage.setItem("adminName", this.adminName);
      }
      if (role === "visitor") {
        this.visitorName = name || "";
        this.visitorDeviceId = deviceId || "";
        localStorage.setItem("visitorName", this.visitorName);
        localStorage.setItem("visitorDeviceId", this.visitorDeviceId);
      }
      localStorage.setItem("token", this.token);
      localStorage.setItem("role", this.role);
    },
    clearSession() {
      this.token = "";
      this.role = "";
      this.adminName = "";
      this.visitorName = "";
      this.visitorDeviceId = "";
      localStorage.removeItem("token");
      localStorage.removeItem("role");
      localStorage.removeItem("adminName");
      localStorage.removeItem("visitorName");
      localStorage.removeItem("visitorDeviceId");
    },
    setCheckIn(checkInId) {
      this.visitor.checkedIn = true;
      this.visitor.checkInId = checkInId;
    },
    setLocation(areaId, areaName) {
      this.visitor.location = { areaId, areaName };
    },
    setVisitorName(name) {
      this.visitorName = name || "";
      localStorage.setItem("visitorName", this.visitorName);
    }
  }
});
