# Live detection lab

This lab tests Viona on traffic that really crosses a network, instead of replayed records. Everything stays on a private network that you own. Do not point any test at a machine or network you do not own.

```
 Attacker VM  ------>  Victim VM (Kora Goods shop + CICFlowMeter)
                              |
                              |  flows.csv (one row per finished flow)
                              v
                  sensor/forward_flows.py  --->  Viona backend  --->  dashboard
```

## 1. Build the isolated network

1. Create two virtual machines (VirtualBox or VMware).
2. Put both on a **host-only** or **internal** network. Do not use bridged or NAT networking for them. This is what keeps test traffic away from every other network.
3. Victim VM: Linux. Attacker VM: the Linux distribution you prefer for security testing.
4. Check that the two machines can reach each other and that neither can reach the internet while you test.

## 2. Run the shop on the victim

```
pip install fastapi uvicorn python-multipart
python labshop/app.py
```

The shop listens on port 9000. Browse it from the attacker VM at `http://<victim-ip>:9000`. It has product pages, search, a cart, a test checkout that takes no payment, and a login page (lab account `demo` / `demo-pass`). `/lab/requests` lists the requests the shop saw, which is your own record of what was sent.

## 3. Extract flows on the victim

Viona's model reads flows, not packets, so a flow extractor has to sit between the network and Viona. Use **CICFlowMeter**, the tool that produced the CICIDS2017 numbers, so that the features match what the model learned. Install and run it by following the instructions in its own repository, capture on the victim's lab network interface, and write its output to a CSV file, for example `flows.csv`.

Other extractors compute similar numbers but not identical ones. The forwarder checks the column names and refuses to send a row that is missing any of the 62 features the model needs. It never fills in a value.

## 4. Start Viona and forward the flows

Run the Viona backend and dashboard, then on the victim:

```
python sensor/forward_flows.py flows.csv --api http://<viona-host>:8000 --start --follow
```

`--start` opens a live session, and `--follow` keeps reading the CSV as CICFlowMeter adds rows. If Viona has an access key, add `--key <key>`. Open the Live detection page and watch the flows arrive.

## 5. Run your tests

Use the tools you are permitted to use inside your own lab, one test at a time. Write down the start and end time of each test so you can match it against the dashboard.

For each test record:
- what was run and for how long
- how many flows Viona scored, how many it flagged, and which class it gave them
- how long after the start the first flag appeared
- anything it missed, or normal browsing it flagged

## 6. Report it honestly

The model learned from 2017 traffic and 2017 attack tools. Results from your lab will probably be lower than the 99.8% measured on the dataset. That gap is a result, not a failure. Report the numbers you get, per attack type, and say what differs between your lab and the dataset.

Viona's wording stays the same here: a flag is a potential intrusion, not a confirmed attack.
