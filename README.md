# Практика №2. To do list на fastapi
## Назначение
**REST api сервис для управления списком задач.**
Включает в себя:
1. Полный набор crud операций над задачами.
2. Dto (pydantic) и entity (sqlalchemy) сущности для задачи.
3. Асинхронную работу с бд используя sqlalchemy.ext.asyncio.
4. Фоновую задачу, которая выполняется периодически и наполняет базу данных новыми задачами из открытого API jsonplaceholder по аналогичной тематике. Фоновую задачу возможно вызвать мануально.
5. Уведомления о выполнения фоновой задачи попадают в брокер сообщений nats.
6. WebSocket канал отправляет уведомления о добавление новой задачи в базу данных в ходе периодического обновления. 
Все операции работают асинхронно.
## Запуск 
**Через Docker:**  
```commandline
git clone https://github.com/Raul1883/web_api_second_task.git
cd web_api_second_task
docker compose up --build -d
```
Приложение будет доступно на http://localhost:8000/, документация: http://localhost:8000/docs

**Мануальная установка**  
*linux/macOS:*
```
git clone https://github.com/Raul1883/web_api_second_task.git
cd web_api_second_task
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app
```
*windows:*
```
git clone https://github.com/Raul1883/web_api_second_task.git
cd web_api_second_task
python -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
uvicorn app.main:app
```

Так же необходимо запустить брокер сообщений NATS любым удобным способом, например:
`docker run -d --name nats-server -p 4222:4222 -p 8222:8222 nats:latest`  

Приложение будет доступно на http://localhost:8000/, документация: http://localhost:8000/docs
## Детали реализации
### main.py
Точка входа в приложение. Все api эндпоинты находятся здесь. Управление жизненным циклом приложения при помощи lifespan (рекомендуется на замену устаревшим @on_startup).
Инициализация всех ключевых сервисов.

#### **Инициализация и lifespan**
Управляет жизненным циклом базы данных, периодической задачи, клиента брокера сообщений.

#### **API**
- **GET** `/tasks`: **get_all_tasks** (Получить все задачи)
- **POST** `/tasks`: **create_task** (Создать задачу)
- **GET** `/tasks/{id}`: **get_task_by_id** (Получить задачу по ID)
- **PATCH** `/tasks/{id}`: **update_task** (Обновить задачу)
- **DELETE** `/tasks/{id}`: **delete_task** (Удалить задачу)
- **POST** `/task-generator/run`: **find_new_task** (Запуск периодической функции)

#### Web socket
`connect_websocket()` - управляет подключениями.
`send_notification()` - отправляет уведомления всем подключенным клиентам. Вызывается брокером сообщений при создании новой задачи полученной периодически. 

### models 
#### db.py
Инициализация и управление асинхронной sqlite базой данных, менеджер сессий. 
#### task.py
Сущность Task для sqlalchemy, ORM для работы с бд.
Сущности TaskCreateDTO, TaskUpdate и TaskDTO - pydantic модели для api взаимодействия. 

### broker.py
Класс инкапсулирующий логику nats клиента, включающий создание и завершение соединения, а также подписку и публикацию событий. 
Тема для публикации передается как входной параметр при создании.

### web_socket_manager.py
Класс инкапсулирующий логику работы с веб сокетами. Управляет подключением и отключением клиентов, а также отправкой личных и публичных (broadcast) сообщений.

### data_finder.py
Периодическая задача по сбору новых элементов для todo листа. Включает в себя httpx обращения к публичному api, которое содержит 200 элементов задач вида:
```
  {
    "userId": 1,
    "id": 1,
    "title": "delectus aut autem",
    "completed": false
  }
```
Конвертирует задачи в подходящий для кода приложения формат, вызывается периодически в бесконечном цикле. 
При каждом создании новой задачи в очередь добавляется сообщение с id новой задачи.