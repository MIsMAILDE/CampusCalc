# CampusCalc

A small Python web app for a Cloud Computing group project. Flask handles the calculator pages, Waitress serves the app, and Python's unittest checks the results. No sign-in, database or dataset is needed.

The repository includes a Dockerfile and automated tests. Jenkins and GitHub Actions can each build an image, publish it to Docker Hub, deploy it to Azure App Service and check its version at `/health`. Keep deployment credentials outside the repository.

## 1. Start CampusCalc on your laptop

Extract all the files first. On Windows, double-click **Start_Windows.bat**. It uses Python 3.9 or later, creates a local .venv folder, installs the two packages in requirements.txt and runs the tests. You need internet for the first installation. On Ubuntu, run `python3 start_local.py` from this folder with Python and venv installed.

Keep the terminal open. Look for **OK** after the tests. On Windows, the browser should open. If it doesn't, open the address printed in the terminal. The launcher tries port 8000 first and picks another port up to 8009 if needed.

Try **425** marks earned out of **500**. Click **Calculate percentage**. Look for **85.00%**. Take a screenshot with the address bar and result visible. Press Ctrl+C inside the terminal to stop the app.

The course brief specifies a group of 3–4. If working alone, ask the instructor about approval and an alternative for the peer review and collaboration requirements. Keep a record of your actual work.

## 2. Try the four modules

| Page | Example | What to explain |
| --- | --- | --- |
| Marks | 425 out of 500 | Divide 425 by 500 and multiply by 100 to get 85%. |
| Attendance | 14 of 20 classes, target 75% | Attendance is 70%. Attending four more gives 18 out of 24, exactly 75%. |
| Semester GPA | 4.0, 3.5 and 3.0 grade points with 3, 2 and 3 credit hours | Divide 28 weighted points by 8 hours to get 3.50 on a 4.00 scale. |
| Final exam | 78% coursework average, 40% exam weight, 80% target | Coursework contributes 46.8 points. You need 33.2 of the remaining 40 points, or 83% on the final. |

The final exam calculator at `/exam` assumes the final is the only remaining assessment. The score rounds up to the nearest 0.01 percentage point. If you have reached the target, the minimum is zero. If the target is out of reach, the calculator shows the highest possible course grade.

The attendance target is editable. For GPA, enter grade points from your own course records. The calculator does not assign letter grades.

## 3. Try Docker

From the same folder, with Docker running, use the following commands in a terminal.

```bash
docker build --build-arg APP_VERSION=v1 -t campuscalc:v1 .
docker run -d --name campuscalc-demo -p 127.0.0.1:8000:8000 campuscalc:v1
docker logs campuscalc-demo
```

Open [the health check](http://127.0.0.1:8000/health) again. Look for status `ok` and version `v1`. Check that the page footer shows the same version. Stop and remove this demo container when finished.

```bash
docker stop campuscalc-demo
docker rm campuscalc-demo
```

The app reads `HOST`, `PORT` and `APP_VERSION`. The Dockerfile listens on all container interfaces on port 8000. Configure your Azure host to send requests to the same container port. Give each release a unique version and Docker Hub tag so you can identify and restore it.

## Health Check
Open /health to verify application availability and version.
