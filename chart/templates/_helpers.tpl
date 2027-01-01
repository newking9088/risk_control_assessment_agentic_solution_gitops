{{- define "labels" -}}
app.kubernetes.io/name: {{ .name }}
app.kubernetes.io/instance: {{ .root.Release.Name }}
{{- end }}

{{- define "pod.security" -}}
automountServiceAccountToken: false
securityContext:
  runAsNonRoot: true
  runAsUser: {{ .user | default 10001 }}
  runAsGroup: {{ .user | default 10001 }}
  fsGroup: {{ .user | default 10001 }}
  seccompProfile:
    type: RuntimeDefault
  {{- if .lowPort }}
  sysctls:
    # Lets nginx open port 80 without root.
    - name: net.ipv4.ip_unprivileged_port_start
      value: "0"
  {{- end }}
{{- end }}

{{- define "container.security" -}}
securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop: [ALL]
{{- end }}

{{/* Values that differ per environment, for the sign-in service and the job that adds accounts. */}}
{{- define "auth.env" -}}
- name: NODE_ENV
  value: {{ hasPrefix "https://" .Values.url | ternary "production" "development" }}
- name: BETTER_AUTH_URL
  value: {{ .Values.url | quote }}
- name: TRUSTED_ORIGINS
  value: {{ .Values.url | quote }}
{{- range list "DATABASE_URL" "BETTER_AUTH_SECRET" }}
- name: {{ . }}
  valueFrom:
    secretKeyRef: { name: {{ $.Values.secretName }}, key: {{ . }} }
{{- end }}
{{- end }}
