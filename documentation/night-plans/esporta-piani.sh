#!/bin/sh
# Legge una copia SQLite locale. Un solo documento JSON su stdout.
set -eu
[ "$#" = 2 ] && [ -f "$2" ] || {
  echo "Uso: sh esporta-piani.sh vaonis|dwarflab|zwo copia-database" >&2
  exit 2
}
case "$2" in /*) db=$2 ;; *) db=./$2 ;; esac
case "$1" in
vaonis)
  sqlite3 -batch -bail -init /dev/null -readonly "$db" <<'SQL'
SELECT json_object('plans',json_group_array(json(data)))
FROM PlannedNightEntity WHERE deleteDate IS NULL;
SQL
  ;;
dwarflab)
  sqlite3 -batch -bail -init /dev/null -readonly "$db" <<'SQL'
SELECT json_object('schedules',json_group_array(json_object(
 'schedule_id',s.schedule_id,'schedule_name',s.schedule_name,'scheduleTime',s.scheduleTime,
 'hardware_version',s.hardware_version,'param_mode',s.param_mode,'param_version',s.param_version,
 'start_time',s.start_time,'end_time',s.end_time,'params',s.params,
 'shooting_tasks',json((SELECT json_group_array(json_object(
 'schedule_task_id',t.task_id,'schedule_id',t.schedule_id,'params',t.params,
 'param_mode',t.param_mode,'param_version',t.param_version,'createFrom',t.createFrom))
 FROM (SELECT * FROM ShootingTask WHERE schedule_id=s.schedule_id
 ORDER BY CASE WHEN json_valid(params) THEN json_extract(params,'$.startTime') END,task_id) t))
))) FROM ShootingSchedule s;
SQL
  ;;
zwo)
  sqlite3 -batch -bail -init /dev/null -readonly "$db" <<'SQL'
SELECT json_object('plans',json_group_array(json_object(
 'planId',p.planId,'planName',p.planName,'isDraft',p.isDraft,
 'recommendDurationMinute',p.recommendDurationMinute,'wideIncrementId',p.wideIncrementId,
 'targets',json((SELECT json_group_array(json_object(
 'targetId',t.targetId,'targetName',t.targetName,'aliasName',t.aliasName,
 'startMin',t.startMin,'durationMin',t.durationMin,'ra',t.ra,'dec',t.dec,
 'lpFilter',t.lpFilter,'scale',t.scale,'angle',t.angle,'starMapAngle',t.starMapAngle,
 'estimatedHours',t.estimatedHours,'settingJson',t.settingJson,
 'cameraMode',t.cameraMode,'aiGenerated',t.aiGenerated))
 FROM (SELECT * FROM Target WHERE planId=p.planId ORDER BY startMin,id) t))
))) FROM Plan p WHERE p.deleted=0;
SQL
  ;;
*) echo "App sconosciuta: $1" >&2; exit 2 ;;
esac
