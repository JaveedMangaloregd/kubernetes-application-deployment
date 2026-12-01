# Kubernetes Application Deployment & Troubleshooting

A hands-on Kubernetes project that deploys a Python Flask application to
a local Minikube cluster and practises diagnosing common Kubernetes
workload, scheduling, networking, configuration, health-check, and
storage failures.

> **Status:** This README is a project guide and troubleshooting
> reference. Mark a lab complete only after you have run it, captured
> the evidence, fixed the issue, and verified the result.

## 1. Project goals

-   Build and containerize a Flask application with Docker.
-   Deploy it to Kubernetes using Deployments, ReplicaSets, and Pods.
-   Expose the application with a Service.
-   Scale replicas and demonstrate self-healing.
-   Practise troubleshooting common Kubernetes failures.
-   Manage configuration with ConfigMaps and Secrets.
-   Configure readiness and liveness probes.
-   Understand resource requests, limits, scheduling, and OOMKilled.
-   Use PersistentVolumeClaims (PVCs).
-   Perform Deployment rollouts, restarts, and rollbacks.
-   Document practical troubleshooting evidence for interviews.

## 2. Technology stack

  -----------------------------------------------------------------------
  Technology                          Purpose
  ----------------------------------- -----------------------------------
  Ubuntu on WSL2                      Linux development environment

  Docker                              Build container images

  Minikube                            Local Kubernetes cluster

  Kubernetes / kubectl                Container orchestration and cluster
                                      operations

  Python / Flask                      Sample web application

  YAML                                Kubernetes resource definitions

  Git / GitHub                        Version control and documentation
  -----------------------------------------------------------------------

This project is designed to run locally and does not require paid AWS
resources.

## 3. Architecture

``` text
Windows + Ubuntu WSL2
        |
      kubectl
        |
   Minikube cluster
        |
 Namespace: project6
        |
  +-----+------------------+
  |                        |
Deployment              Service
flask-app            flask-service
  |
ReplicaSet
  |
+-----+------+
|            |
Pod 1       Pod 2
|            |
Flask       Flask
container   container
  \          /
   \        /
    Service
       |
  port-forward
       |
localhost:8080
```

The Deployment maintains the desired number of replicas. The Service
provides a stable endpoint and routes traffic to matching, ready Pods.
`kubectl port-forward` provides temporary local access for development
and testing.

## 4. Suggested repository structure

Adapt this structure to match the files already in your repository. Keep
manifest paths consistent with the commands in this README.

``` text
project-6-kubernetes/
├── app/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── kubernetes/
│   ├── namespace.yaml
│   ├── deployment.yaml
│   ├── service.yaml
│   ├── configmap.yaml
│   ├── secret.yaml
│   ├── storage.yaml
│   └── storage-test.yaml
├── troubleshooting/
│   ├── image-error.yaml
│   ├── crash-error.yaml
│   ├── config-error.yaml
│   ├── scheduling-error.yaml
│   ├── oom-error.yaml
│   ├── readiness-error.yaml
│   ├── liveness-error.yaml
│   ├── service-error.yaml
│   ├── volume-error.yaml
│   └── lab-notes/
├── screenshots/
├── .gitignore
└── README.md
```

## 5. Prerequisites and cluster setup

Run these commands in Ubuntu WSL2:

``` bash
docker --version
kubectl version --client
minikube version
```

Start Minikube (if it is not already running):

``` bash
minikube start --driver=docker
minikube status
kubectl cluster-info
kubectl get nodes
```

The Minikube node should be `Ready`. If Docker Desktop supplies the
Docker engine to WSL2, make sure Docker Desktop is running and WSL
integration is enabled for Ubuntu.

Create or verify the project namespace:

``` bash
kubectl create namespace project6
kubectl get namespace project6
```

If the namespace already exists, the `create` command may report that it
already exists; that is not a problem.

## 6. Build and deploy the Flask application

### Build the image

From the directory containing the Dockerfile:

``` bash
docker build -t k8s-project6:v1 .
minikube image load k8s-project6:v1
minikube image ls
```

For an image loaded directly into Minikube, the Deployment can use:

``` yaml
image: k8s-project6:v1
imagePullPolicy: Never
```

This tells Kubernetes not to try pulling that image from a remote
registry.

### Apply the Deployment and Service

Adjust paths if your manifests are stored elsewhere:

``` bash
kubectl apply -f kubernetes/deployment.yaml
kubectl apply -f kubernetes/service.yaml
kubectl rollout status deployment/flask-app -n project6
```

Inspect the resources:

``` bash
kubectl get deployments -n project6
kubectl get replicasets -n project6
kubectl get pods -n project6 -o wide
kubectl get services -n project6
kubectl get endpoints flask-service -n project6
```

### Access the application

In Terminal 1, start port forwarding and leave that terminal running:

``` bash
kubectl port-forward service/flask-service 8080:5000 -n project6
```

In Terminal 2:

``` bash
curl http://localhost:8080
curl http://localhost:8080/health
```

The port-forward process must remain active. If you press `Ctrl+C`, the
local listener stops and `localhost:8080` will no longer work.

A NodePort Service and `minikube service` are alternative access
methods. With the Docker driver on Linux/WSL2, Minikube may create a
tunnel and display a temporary localhost URL; keep the tunnel process
running while using that URL.

## 7. Essential inspection commands

``` bash
# Workloads
kubectl get pods -n project6 -o wide
kubectl get deployments -n project6
kubectl get replicasets -n project6

# Networking
kubectl get services -n project6
kubectl get endpoints -n project6

# Detailed diagnosis
kubectl describe pod <pod-name> -n project6
kubectl describe deployment flask-app -n project6
kubectl describe service flask-service -n project6

# Logs
kubectl logs <pod-name> -n project6
kubectl logs <pod-name> --previous -n project6
kubectl logs -f <pod-name> -n project6

# Events, oldest to newest
kubectl get events -n project6 --sort-by=.metadata.creationTimestamp

# Node capacity and allocated resources
kubectl describe node minikube
```

`kubectl describe` is especially useful because it shows resource
details, conditions, and Events. `kubectl logs --previous` requests logs
from the last terminated container instance, if those logs remain
available. Empty logs can be expected if the process did not write to
standard output or standard error.

## 8. Scaling and self-healing

Scale the Flask Deployment to four replicas:

``` bash
kubectl scale deployment flask-app --replicas=4 -n project6
kubectl get pods -n project6
kubectl get deployment flask-app -n project6
```

Scale back to two:

``` bash
kubectl scale deployment flask-app --replicas=2 -n project6
```

To demonstrate self-healing, delete one Pod managed by the Deployment:

``` bash
kubectl get pods -n project6
kubectl delete pod <flask-pod-name> -n project6
kubectl get pods -n project6 -w
```

The ReplicaSet observes that the number of replicas is below the desired
count and creates a replacement. This is Kubernetes controller
reconciliation: controllers continually work toward the desired state
declared in the Deployment.

## 9. Troubleshooting labs

Use the same incident workflow for every lab:

1.  **Observe** the status with `kubectl get`.
2.  **Inspect** the resource with `kubectl describe`.
3.  **Collect evidence** from Events, logs, labels, resource requests,
    configuration references, or endpoints.
4.  **Identify the root cause** rather than assuming the first visible
    error is the cause.
5.  **Fix** the manifest, image, configuration, resource request, or
    dependency.
6.  **Recreate or reapply** the resource as required.
7.  **Verify** that the expected status and application behaviour are
    restored.
8.  **Document** the symptom, evidence, root cause, fix, and
    verification.

### Lab 1 --- ErrImagePull / ImagePullBackOff

**Meaning:** Kubernetes cannot retrieve the requested container image.
`ErrImagePull` is a failed pull attempt. `ImagePullBackOff` means
Kubernetes is delaying subsequent attempts.

**Common causes:** - Incorrect image name or tag. - Image tag does not
exist. - Private registry credentials are missing or invalid. -
Registry, DNS, network, proxy, or TLS connectivity problem. - Image is
not available to the node when using a local-image workflow.

Example faulty Deployment:

``` yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: image-error
  namespace: project6
spec:
  replicas: 1
  selector:
    matchLabels:
      app: image-error
  template:
    metadata:
      labels:
        app: image-error
    spec:
      containers:
        - name: nginx
          image: nginx:this-image-does-not-exist
```

Apply and diagnose:

``` bash
kubectl apply -f troubleshooting/image-error.yaml
kubectl get pods -n project6
kubectl describe pod -l app=image-error -n project6
kubectl get events -n project6 --sort-by=.metadata.creationTimestamp
```

**Fix:** use a valid image/tag, or make the required image available to
the cluster. For example, change the image to `nginx:latest`, then apply
the manifest and verify the Deployment.

``` bash
kubectl apply -f troubleshooting/image-error.yaml
kubectl rollout status deployment/image-error -n project6
```

**Project observation:** a BusyBox pull attempt previously showed
`http: server gave HTTP response to HTTPS client`, followed later by
successful pulls. That message points to a registry
communication/proxy/protocol issue during that attempt. It is different
from a deliberately invalid image tag. Always inspect the current Events
before choosing a fix.

**Interview response:** I check the image reference and tag, registry
authentication, node connectivity, and Events. I correct the image or
registry access and verify that the Pod becomes `Running` and `Ready`.

### Lab 2 --- CrashLoopBackOff

**Meaning:** a container starts and repeatedly exits. Kubernetes
restarts it according to the Pod restart policy, with increasing delays
between repeated failures.

**Common causes:** application process exits with an error, incorrect
command or entrypoint, missing configuration, failed dependency
connection, or application initialisation failure.

Example faulty Pod:

``` yaml
apiVersion: v1
kind: Pod
metadata:
  name: crash-error
  namespace: project6
spec:
  containers:
    - name: crash-container
      image: busybox:latest
      command:
        - /bin/sh
        - -c
        - |
          echo "Starting application..."
          echo "ERROR: Application failed to initialize"
          exit 1
```

Apply and diagnose:

``` bash
kubectl apply -f troubleshooting/crash-error.yaml
kubectl get pods -n project6 -w
kubectl describe pod crash-error -n project6
kubectl logs crash-error -n project6
kubectl logs crash-error --previous -n project6
```

Expected evidence includes a terminated container with exit code `1`.
The example prints an error before exiting so there should be log output
when logs are available.

**Fix:** correct the failing command or application. For this
demonstration, replace the command with a long-running process:

``` yaml
command:
  - /bin/sh
  - -c
  - |
    echo "Application starting..."
    echo "Application started successfully"
    sleep 3600
```

For a standalone Pod, recreate it after changing the manifest:

``` bash
kubectl delete pod crash-error -n project6
kubectl apply -f troubleshooting/crash-error.yaml
kubectl get pod crash-error -n project6
```

**Interview response:** I inspect the Pod description, termination
reason, exit code, restart count, current logs, and previous logs. Then
I investigate the process command, configuration, and dependencies
before fixing and verifying the workload.

### Lab 3 --- CreateContainerConfigError

**Meaning:** Kubernetes cannot construct the container configuration,
often because a referenced ConfigMap, Secret, or required key is
missing.

Example: the Pod references a ConfigMap called `missing-config` that
does not exist.

``` yaml
apiVersion: v1
kind: Pod
metadata:
  name: config-error
  namespace: project6
spec:
  containers:
    - name: config-container
      image: nginx:latest
      envFrom:
        - configMapRef:
            name: missing-config
```

Diagnose:

``` bash
kubectl get pods -n project6
kubectl describe pod config-error -n project6
kubectl get configmaps -n project6
```

Fix by creating the referenced ConfigMap:

``` bash
kubectl create configmap missing-config \
  --from-literal=APP_MODE=production \
  -n project6
```

Verify:

``` bash
kubectl get pod config-error -n project6
kubectl describe pod config-error -n project6
```

### Lab 4 --- Pending / FailedScheduling

**Meaning:** the Pod has not been assigned to a node. Insufficient CPU
or memory is one possible cause. Other causes include node selectors,
affinity, taints/tolerations, and unbound PVCs.

Example faulty Pod with excessive requests:

``` yaml
apiVersion: v1
kind: Pod
metadata:
  name: scheduling-error
  namespace: project6
spec:
  containers:
    - name: memory-container
      image: nginx:latest
      resources:
        requests:
          memory: "20Gi"
          cpu: "10"
```

Apply and diagnose:

``` bash
kubectl apply -f troubleshooting/scheduling-error.yaml
kubectl get pods -n project6
kubectl describe pod scheduling-error -n project6
kubectl describe node minikube
```

Review Events for messages such as `Insufficient memory` or
`Insufficient cpu`. Check node `Allocatable` and `Allocated resources`,
along with selectors, affinity, taints/tolerations, and PVC status.

**Why preemption may not help:** preemption can evict eligible
lower-priority Pods to reclaim resources, but it cannot create node
capacity. If a request exceeds the node's total allocatable capacity,
evicting other Pods will not make the request fit.

**Fix:** use realistic requests for the local cluster:

``` yaml
resources:
  requests:
    memory: "64Mi"
    cpu: "100m"
```

Pod resource requests are not generally mutable on an existing Pod.
After editing this standalone Pod manifest, delete and recreate the Pod:

``` bash
kubectl delete pod scheduling-error -n project6
kubectl apply -f troubleshooting/scheduling-error.yaml
kubectl get pod scheduling-error -n project6
```

**Interview response:** I inspect scheduling Events and node
allocatable/allocated resources, then check resource requests,
selectors, affinity, taints/tolerations, and storage dependencies. I
correct the constraint and verify that the Pod is scheduled.

### Lab 5 --- OOMKilled

**Meaning:** the container was terminated after exceeding its memory
limit.

Diagnose:

``` bash
kubectl describe pod <pod-name> -n project6
kubectl get pod <pod-name> -n project6 -o yaml
```

Look for a terminated state with reason `OOMKilled`.

**Troubleshooting approach:** - Check the container's memory limit and
requests. - Inspect application logs and memory usage. - Look for memory
leaks or unexpectedly large workloads. - Optimise the application or set
an appropriate limit based on observed use. - Verify that the container
stops being OOM-killed.

Do not automatically increase memory without investigating the cause.

### Lab 6 --- Readiness probe failure

**Meaning:** the container may be running, but Kubernetes does not
consider it ready to receive Service traffic.

A common test fault is configuring an HTTP readiness probe to request a
path that returns an error.

Diagnose:

``` bash
kubectl describe pod <pod-name> -n project6
kubectl get pods -n project6
kubectl get endpoints flask-service -n project6
```

**Fix:** use the correct path, port, and timing for the application's
health endpoint. This project's Flask health endpoint is `/health` on
port `5000`.

A readiness failure removes the Pod from ready Service endpoints; it
does not by itself restart the container.

### Lab 7 --- Liveness probe failure

**Meaning:** after the configured failure threshold, a failed liveness
probe causes kubelet to restart the container.

Diagnose:

``` bash
kubectl describe pod <pod-name> -n project6
kubectl get pods -n project6
```

Look for liveness probe failure Events and an increasing restart count.

**Fix:** verify the path, port, command, and timing. Avoid overly
aggressive checks for applications that need time to start. A startup
probe can be appropriate for slow-starting applications.

### Lab 8 --- Service selector mismatch / no endpoints

**Meaning:** the Service exists, but has no matching ready Pods to route
traffic to.

Diagnose:

``` bash
kubectl get service broken-service -n project6
kubectl describe service broken-service -n project6
kubectl get pods --show-labels -n project6
kubectl get endpoints broken-service -n project6
```

Compare the Service selector with Pod labels. Also verify that Pods are
Ready and that `targetPort` matches the application's listening port.

**Fix:** correct the selector or Pod labels, then verify that endpoints
appear.

### Lab 9 --- PVC / volume mounting failure

**Meaning:** a Pod may remain Pending or fail during volume setup if its
PVC is missing, not bound, or cannot be mounted.

Diagnose:

``` bash
kubectl get pods -n project6
kubectl describe pod <pod-name> -n project6
kubectl get pvc -n project6
kubectl describe pvc <pvc-name> -n project6
kubectl get pv
```

Check the PVC name and namespace, access mode, requested capacity,
StorageClass, and Events. A PVC is namespaced; the Pod and PVC must be
in the same namespace.

**Fix:** create or correct the PVC and ensure it becomes `Bound`, then
verify that the Pod mounts it successfully.

## 10. ConfigMaps and Secrets

### ConfigMap

ConfigMaps store non-sensitive configuration separately from the image.

Example:

``` yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: flask-config
  namespace: project6
data:
  APP_ENV: production
  APP_VERSION: "2.0"
  APP_MESSAGE: "Welcome to our Kubernetes project"
```

Apply and inspect:

``` bash
kubectl apply -f kubernetes/configmap.yaml
kubectl get configmaps -n project6
kubectl describe configmap flask-config -n project6
```

### Secret

Secrets store sensitive values such as passwords and tokens.

``` yaml
apiVersion: v1
kind: Secret
metadata:
  name: flask-secret
  namespace: project6
type: Opaque
stringData:
  DB_USERNAME: admin
  DB_PASSWORD: replace-with-a-demo-value
```

Apply and inspect:

``` bash
kubectl apply -f kubernetes/secret.yaml
kubectl get secrets -n project6
kubectl describe secret flask-secret -n project6
```

**Security note:** Secret values are not automatically encrypted just
because the resource is named Secret. Base64 encoding is not encryption.
Never commit real credentials to GitHub. Use demo-only values in this
learning project.

## 11. Health probes and resource management

The Flask application exposes `/` and `/health`. Example container
configuration:

``` yaml
containers:
  - name: flask-container
    image: k8s-project6:v2
    imagePullPolicy: Never
    ports:
      - containerPort: 5000
    readinessProbe:
      httpGet:
        path: /health
        port: 5000
      initialDelaySeconds: 5
      periodSeconds: 10
    livenessProbe:
      httpGet:
        path: /health
        port: 5000
      initialDelaySeconds: 15
      periodSeconds: 20
    resources:
      requests:
        memory: "64Mi"
        cpu: "100m"
      limits:
        memory: "256Mi"
        cpu: "500m"
```

-   **Readiness probe:** determines whether the Pod should receive
    Service traffic.
-   **Liveness probe:** determines whether kubelet should restart a
    container.
-   **Requests:** used by the scheduler when placing a Pod.
-   **Limits:** cap the resources a container can consume.

For applications with slow startup, consider a startup probe instead of
making liveness checks too aggressive.

## 12. Persistent storage

A PersistentVolumeClaim requests storage from the cluster:

``` yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: flask-pvc
  namespace: project6
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
```

Apply and inspect:

``` bash
kubectl apply -f kubernetes/storage.yaml
kubectl get pvc -n project6
kubectl get pv
```

The PVC should become `Bound` if a suitable StorageClass and provisioner
are available.

Mount it into a Pod:

``` yaml
volumes:
  - name: persistent-storage
    persistentVolumeClaim:
      claimName: flask-pvc

containers:
  - name: storage-container
    image: busybox:latest
    command: ["sh", "-c", "sleep 3600"]
    volumeMounts:
      - name: persistent-storage
        mountPath: /data
```

Test persistence by writing a file under `/data`, deleting and
recreating the Pod, and reading the file again. Persistence depends on
the underlying volume and its lifecycle; deleting a Pod does not
normally delete its PVC.

## 13. Deployment rollouts and rollback

Inspect rollout history:

``` bash
kubectl rollout history deployment/flask-app -n project6
```

Restart the Deployment:

``` bash
kubectl rollout restart deployment/flask-app -n project6
kubectl rollout status deployment/flask-app -n project6
```

For a controlled rollback exercise, make a reversible change to the
Deployment image, observe the failed rollout, and then run:

``` bash
kubectl rollout undo deployment/flask-app -n project6
kubectl rollout status deployment/flask-app -n project6
kubectl get pods -n project6
```

Verify the restored image, Pod readiness, and application response.

## 14. Troubleshooting quick reference

  -------------------------------------------------------------------------------
  Symptom                        First checks             Common investigation
                                                          area
  ------------------------------ ------------------------ -----------------------
  `Pending`                      `kubectl describe pod`   Scheduling, resources,
                                                          PVCs, taints, affinity

  `ErrImagePull`                 `kubectl describe pod`   Image reference,
                                                          registry, network,
                                                          credentials

  `ImagePullBackOff`             `describe` and Events    Repeated image-pull
                                                          failure and backoff

  `CrashLoopBackOff`             `logs --previous`,       Process exit, command,
                                 `describe`               configuration,
                                                          dependencies

  `CreateContainerConfigError`   `kubectl describe pod`   Missing ConfigMap,
                                                          Secret, or key

  `OOMKilled`                    `kubectl describe pod`   Memory limit and
                                                          application memory use

  Running but `0/1` Ready        `kubectl describe pod`   Readiness probe or
                                                          container readiness

  Service has no endpoints       `get endpoints`, Pod     Selector mismatch or
                                 labels                   Pods not Ready

  Volume mount failure           `describe pod`,          PVC binding,
                                 `get pvc`                StorageClass, mount
                                                          setup
  -------------------------------------------------------------------------------

## 15. Cleanup

Delete test resources when the labs are complete. Keep the main Flask
Deployment and Service unless you intend to remove the application.

``` bash
kubectl delete deployment image-error readiness-error liveness-error \
  -n project6 --ignore-not-found

kubectl delete pod crash-error config-error scheduling-error oom-error \
  volume-error storage-test -n project6 --ignore-not-found

kubectl delete service broken-service -n project6 --ignore-not-found
```

If you created the test PVC and no longer need it:

``` bash
kubectl delete pvc flask-pvc -n project6
```

Check the PV reclaim policy first; deleting a PVC can result in
associated storage being deleted.

Stop Minikube:

``` bash
minikube stop
```

Delete the entire local cluster only if you intentionally want to remove
it:

``` bash
minikube delete
```

## 16. Interview questions

Be prepared to explain and demonstrate:

1.  What is the difference between a Pod, ReplicaSet, and Deployment?
2.  How does Kubernetes self-healing work?
3.  What is the difference between `ErrImagePull` and
    `ImagePullBackOff`?
4.  How do you troubleshoot `CrashLoopBackOff`?
5.  Why might `kubectl logs` return no output?
6.  What does `kubectl logs --previous` do?
7.  Why can a Pod remain Pending?
8.  What does "preemption is not helpful for scheduling" mean?
9.  Why can't most Pod fields be changed after creation?
10. What is the difference between readiness and liveness probes?
11. What causes `OOMKilled`?
12. Why can a Service exist but have no endpoints?
13. What is the difference between ConfigMaps and Secrets?
14. What is a PVC?
15. How do you inspect a failed Deployment and roll it back?

Use this structure when answering an incident question:

-   **Symptom:** what you observed.
-   **Investigation:** commands and evidence.
-   **Root cause:** what caused the failure.
-   **Resolution:** what you changed.
-   **Verification:** how you confirmed the fix.

## 17. Project completion checklist

-   [ ] Build the Flask Docker image.
-   [ ] Load the image into Minikube.
-   [ ] Deploy Flask with a Deployment.
-   [ ] Expose Flask with a Service.
-   [ ] Access the application using port-forwarding.
-   [ ] Scale replicas up and down.
-   [ ] Demonstrate self-healing by deleting a managed Pod.
-   [ ] Complete ImagePullBackOff lab.
-   [ ] Complete CrashLoopBackOff lab.
-   [ ] Complete CreateContainerConfigError lab.
-   [ ] Complete Pending / FailedScheduling lab.
-   [ ] Complete OOMKilled lab.
-   [ ] Complete readiness probe lab.
-   [ ] Complete liveness probe lab.
-   [ ] Complete Service selector mismatch lab.
-   [ ] Complete PVC / volume troubleshooting lab.
-   [ ] Configure ConfigMaps and Secrets.
-   [ ] Configure resource requests and limits.
-   [ ] Test persistent storage.
-   [ ] Perform a Deployment restart and rollback.
-   [ ] Add real command outputs and screenshots.
-   [ ] Practise the interview questions.
-   [ ] Push the completed project to GitHub.

------------------------------------------------------------------------

## Learning note

This is a local learning environment, not a production reference
architecture. The troubleshooting manifests intentionally create
failures. Keep test workloads separate from the working application,
never put real credentials in manifests, and clean up test resources
when finished.

The strongest evidence of this project is not simply that the YAML
applies. It is being able to explain what failed, show the command
output that identified the cause, apply a safe fix, and verify the
result.
