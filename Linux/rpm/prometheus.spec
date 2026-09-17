Summary: Prometheus
Name: prometheus
Version: 2.37.5
Release: 1
Prefix: %{_prefix}
License: wuzhou

%description
...

%post
systemctl daemon-reload
systemctl start prometheus.service
systemctl enable prometheus.service

%postun
systemctl stop prometheus.service
systemctl disable prometheus.service
rm -f /usr/lib/systemd/system/prometheus.service 
rm -f /usr/bin/prometheus
rm -f /etc/prometheus/prometheus.yml

%files 
%defattr(-,root,root,0777)
/usr/bin/prometheus
/usr/lib/systemd/system/prometheus.service
/etc/prometheus/prometheus.yml
