export const startPolling = (handler, interval = 300000) => {
  handler();
  const timer = setInterval(handler, interval);
  return () => clearInterval(timer);
};
