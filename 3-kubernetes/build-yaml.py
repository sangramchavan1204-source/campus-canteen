"""Creates the two Kubernetes files from the code in 2-microservices.

canteen.yaml     runs the code on the public Python image. No image build or push needed.
own-images.yaml  runs the images you built with Docker.
Run again after changing the code:  python3 build-yaml.py [your-dockerhub-name]
"""
import pathlib, sys

here = pathlib.Path(__file__).resolve().parent
code = here.parent / "2-microservices"
prefix = sys.argv[1] + "/" if len(sys.argv) > 1 else ""


def configmap(name):
    text = f"apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: {name}-code\ndata:\n"
    for file in sorted((code / name).glob("*")):
        if file.suffix in (".py", ".html"):
            text += f"  {file.name}: |\n"
            text += "".join(f"    {line}\n" if line else "\n" for line in file.read_text(encoding="utf-8").splitlines())
    return text


def deployment(name, own_image):
    image = f"{prefix}canteen-{name}:v1" if own_image else "python:3.12-alpine"
    text = f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
spec:
  replicas: 1
  selector:
    matchLabels: {{app: {name}}}
  strategy:
    rollingUpdate: {{maxSurge: 1, maxUnavailable: 0}}   # start the new pod before stopping the old one
  template:
    metadata:
      labels: {{app: {name}}}
    spec:
      containers:
        - name: {name}
          image: {image}
          imagePullPolicy: IfNotPresent
"""
    if not own_image:
        text += '          command: ["python", "/app/app.py"]\n'
    text += """          env:
            - {name: VERSION, value: v1}
          ports: [{containerPort: 8080}]
          readinessProbe:                 # send users here only when the app is ready
            httpGet: {path: /health, port: 8080}
            periodSeconds: 1
            timeoutSeconds: 2
          lifecycle:
            preStop:                      # finish current users before stopping
              exec: {command: ["sleep", "4"]}
          resources:
            requests: {cpu: 20m, memory: 32Mi}
            limits: {memory: 128Mi}
"""
    if not own_image:
        text += f"""          volumeMounts: [{{name: code, mountPath: /app}}]
      volumes:
        - name: code
          configMap: {{name: {name}-code}}
"""
    return text


def service(name):
    if name == "web":  # open to users on port 30080
        return """apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  type: NodePort
  selector: {app: web}
  ports: [{port: 8080, targetPort: 8080, nodePort: 30080}]
"""
    return f"""apiVersion: v1
kind: Service
metadata:
  name: {name}
spec:
  selector: {{app: {name}}}
  ports: [{{port: 8080, targetPort: 8080}}]
"""


names = ["menu", "payment", "orders", "web"]
for filename, own in (("canteen.yaml", False), ("own-images.yaml", True)):
    parts = []
    for name in names:
        parts += [deployment(name, own), service(name)] + ([] if own else [configmap(name)])
    (here / filename).write_text("---\n".join(parts), encoding="utf-8")
    print("Created", filename)
