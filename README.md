# Campus Canteen: from monolith to microservices

One small food-ordering website, deployed in two ways. Students first see the old way fail, then see how Docker and Kubernetes solve each problem.

```
1. MONOLITH                      2. MICROSERVICES

   Browser                          Browser
      |                                |
+-------------+                       web
|    Menu     |                      /   \
|   Orders    |  one program       menu   orders
|   Payment   |                      ^    /    \
+-------------+                      +---+    payment
```

| Folder | What is inside |
|---|---|
| `1-monolith` | The whole app in one file, and the old-style deploy script |
| `2-microservices` | The same app split into four small services, each with a Dockerfile |
| `3-kubernetes` | Files that run the four services on Kubernetes |

**Total time: about 35 minutes.** If you have only 20, skip Part C and show the Dockerfile for one minute instead.

---

## Before the session

1. Upload this folder to a public GitHub repository named `campus-canteen`.
2. Open two Killercoda playgrounds: **Ubuntu** (Parts A to C) and **Kubernetes** (Part D).
3. Run this in both, with your GitHub username:

```bash
git clone https://github.com/YOUR-USERNAME/campus-canteen.git
cd campus-canteen
```

4. In the Ubuntu playground, run `python3 --version` and `docker compose version`. If Docker Compose is missing, skip Part C.
5. Do one full practice run. Playgrounds expire, so open fresh ones just before the session.

To open the website in Killercoda, use the **Traffic / Ports** menu: port **8080** for Parts A to C, port **30080** for Part D.

---

## Part A. Deploy the old way (5 minutes)

```bash
bash 1-monolith/deploy.sh v1
```

Open port 8080 and order a Masala Dosa. Then show the code: `less 1-monolith/app.py` (press `q` to exit).

**Say:** "Menu, orders and payment are all in one program. This is a monolith. It is simple, and many companies still run one."

---

## Part B. Show the challenges (10 minutes)

Keep the website visible. The health bars turn red by themselves.

### Challenge 1: one bug stops everything

Type the coupon `CRASH` and order a Vada Pav. **All three parts go down.**

```bash
tail -n 3 ~/canteen-server/app.log
```

**Ask:** "The bug is only in payment. Why can't I even see the menu?"
**Answer:** It is one program. When it stops, everything in it stops. Nobody restarts it until an engineer logs in.

Bring it back: `bash 1-monolith/deploy.sh v1`

### Challenge 2: a small change stops the whole website

"The canteen wants to add Cold Coffee to the menu. One line of code."

```bash
bash 1-monolith/deploy.sh v2
```

Cold Coffee appears, but **orders and payment also went red** while the app restarted.

**Ask:** "Would you do this at lunch time?" This is why companies deployed at midnight.

### Challenge 3: you cannot grow only one part

"It is lunch time and only payment is slow. Let me start one more copy."

```bash
python3 1-monolith/app.py
```

After 5 seconds: `Address already in use`. The port is taken. Even on another port or server, you must copy the **whole** app, not just payment.

### Challenge 4: "it works on my machine"

```bash
python3 --version
```

**Ask:** "What if my laptop has a different version from the server?" The app may behave differently or not start at all.

---

## Part C. Docker, then microservices (8 minutes)

Stop the old app first:

```bash
kill $(cat ~/canteen-server/app.pid)
```

**Step 1. Put the monolith in a container**

```bash
cat 1-monolith/Dockerfile
docker build -t canteen-monolith:v1 1-monolith
docker run -d --name canteen -p 8080:8080 canteen-monolith:v1
```

**Say:** "The app and its Python version now travel together. Challenge 4 is solved. But it is still a monolith, so the other three remain."

```bash
docker rm -f canteen
```

**Step 2. Split it into four services**

```bash
cd 2-microservices
docker compose up -d --build
docker compose ps
```

Refresh port 8080. It is the same website, but the header now says **Microservices**, and each part runs on its own server name.

**Step 3. Use the CRASH coupon again**

Only **Payment** goes red. Menu and Orders keep working.

```bash
docker compose ps -a
```

**Ask:** "Better. But payment is still down. Who will restart it at 2 AM?" This leads to Kubernetes.

```bash
docker compose down
cd ..
```

---

## Part D. Kubernetes (12 minutes)

In the **Kubernetes** playground:

```bash
kubectl apply -f 3-kubernetes/canteen.yaml
kubectl get pods
```

When all four pods show `1/1`, open port **30080**.

### Fix 1: it repairs itself

Use the `CRASH` coupon. Payment goes red, then **turns green in a few seconds without anyone touching it**.

```bash
kubectl get pods
kubectl logs deployment/orders --tail=5
```

Payment shows `RESTARTS 1`. The orders log shows `cannot reach the payment service`. That is how a support engineer finds the cause.

### Fix 2: grow only the part you need

```bash
kubectl scale deployment payment --replicas=3
kubectl get pods
```

Wait until all three are `1/1`, then use `CRASH` again. Payment recovers in about a second, because the other two copies take over.

*Repeated crashes make Kubernetes wait longer before each restart (`CrashLoopBackOff`). This is normal, so use the coupon only once in Fix 1 and once here.*

### Fix 3: update with no downtime

```bash
kubectl set env deployment/menu VERSION=v2
kubectl rollout status deployment/menu
```

Cold Coffee appears and **every bar stays green**. Only the menu was updated. Compare this with Challenge 2.

### Fix 4: a bad release does not hurt users

```bash
kubectl set image deployment/menu menu=python:wrongtag
kubectl get pods
```

The new pod shows `ErrImagePull` or `ImagePullBackOff`, but the website still works because the old pod keeps running.

```bash
kubectl rollout undo deployment/menu
```

---

## Summary slide

| Challenge | Old way | Docker + microservices + Kubernetes |
|---|---|---|
| Bug in payment | Whole website down | Only payment affected, restarts itself |
| Add one menu item | Whole website stops | Only menu updated, no downtime |
| Lunch-time rush | Copy the whole app | Add copies of payment only |
| "Works on my machine" | Versions can differ | Same container everywhere |
| Bad release | Users see an error | Old version keeps running, undo in one command |

**Be honest with students:** microservices are not always better. They add network calls, more logs to check and more things to manage. A small team with a small app can start with a monolith.

---

## Questions students may ask

**Which of the fixes comes from what?** Docker solves "works on my machine". Microservices keep a failure in one part. Kubernetes restarts, scales and updates.

**Can Kubernetes run a monolith too?** Yes. It would restart it and update it without downtime, but a payment bug would still take the menu down with it, and you would scale the whole app.

**Where is the database?** Left out to keep the demo small. In real microservices, each service usually owns its data.

**Is the crash real?** The program really stops, but the bug is planted: the coupon `CRASH` triggers it. The 5-second start is also added, in both versions, to act like a larger app.

**Why does `canteen.yaml` contain the code?** So the live demo needs no image upload. It runs the same code on the public Python image. Real projects use their own images, as below.

---

## Student project: use your own images

Needs Docker and a free Docker Hub account. Replace `yourname`.

```bash
docker login
for s in web menu orders payment; do
  docker build -t yourname/canteen-$s:v1 2-microservices/$s
  docker push yourname/canteen-$s:v1
done
python3 3-kubernetes/build-yaml.py yourname
kubectl apply -f 3-kubernetes/own-images.yaml
```

Then: add a new dish, build `v2` of only the menu service, and release it without downtime.

If you change the code in `2-microservices`, run `python3 3-kubernetes/build-yaml.py` again to update both files.
