import api from './client'

/** 服务器server监控：独立监控程序每 5 分钟巡检写出的结果（所有人可看） */
export const getServerMonitor = () => api.get('/server-monitor/')

/** 立即巡检：1 分钟内完成 */
export const runServerMonitor = () => api.post('/server-monitor/run/')
