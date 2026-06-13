import os
import subprocess
from django.conf import settings
from django.shortcuts import render, redirect
from .models import UserRegistrationModel
from django.contrib import messages

def UserRegisterActions(request):
    if request.method == 'POST':
        user = UserRegistrationModel(
            name=request.POST['name'],
            loginid=request.POST['loginid'],
            password=request.POST['password'],
            mobile=request.POST['mobile'],
            email=request.POST['email'],
            locality=request.POST['locality'],
            address=request.POST['address'],
            city=request.POST['city'],
            state=request.POST['state'],
            status='waiting'
        )
        user.save()
        messages.success(request,"Registration successful!")
    return render(request, 'UserRegistrations.html') 


def UserLoginCheck(request):
    if request.method == "POST":
        loginid = request.POST.get('loginid')
        pswd = request.POST.get('pswd')
        print("Login ID = ", loginid, ' Password = ', pswd)
        try:
            check = UserRegistrationModel.objects.get(loginid=loginid, password=pswd)
            status = check.status
            print('Status is = ', status)
            if status == "activated":
                request.session['id'] = check.id
                request.session['loggeduser'] = check.name
                request.session['loginid'] = loginid
                request.session['email'] = check.email
                data = {'loginid': loginid}
                print("User id At", check.id, status)
                return render(request, 'users/UserHomePage.html', {})
            else:
                messages.success(request, 'Your Account Not at activated')
                return render(request, 'UserLogin.html')
        except Exception as e:
            print('Exception is ', str(e))
            pass
        messages.success(request, 'Invalid Login id and password')
    return render(request, 'UserLogin.html', {})

def UserHome(request):
    return render(request, 'users/UserHomePage.html', {})


def index(request):
    return render(request,"index.html")

import random
from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.contrib import messages
from .models import UserRegistrationModel

otp_storage = {}  # Temporary dictionary to store OTPs

def send_otp(email):
    otp = random.randint(100000, 999999)  # Generate a 6-digit OTP
    otp_storage[email] = otp

    subject = "Password Reset OTP"
    message = f"Your OTP for password reset is: {otp}"
    from_email = "saikumardatapoint1@gmail.com"  # Change this to your email
    send_mail(subject, message, from_email, [email])

    return otp

def forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email")

        if UserRegistrationModel.objects.filter(email=email).exists():
            send_otp(email)
            request.session["reset_email"] = email  # Store email in session
            return redirect("verify_otp")
        else:
            messages.error(request, "Email not registered!")

    return render(request, "users/forgot_password.html")

def verify_otp(request):
    if request.method == "POST":
        otp_entered = request.POST.get("otp")
        email = request.session.get("reset_email")

        if otp_storage.get(email) and str(otp_storage[email]) == otp_entered:
            return redirect("reset_password")
        else:
            messages.error(request, "Invalid OTP!")

    return render(request, "users/verify_otp.html")

def reset_password(request):
    if request.method == "POST":
        new_password = request.POST.get("new_password")
        email = request.session.get("reset_email")

        if UserRegistrationModel.objects.filter(email=email).exists():
            user = UserRegistrationModel.objects.get(email=email)
            user.password = new_password  # Updating password
            user.save()
            messages.success(request, "Password reset successful! Please log in.")
            return redirect("UserLoginCheck")

    return render(request, "users/reset_password.html")

from django.shortcuts import render
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D
from tensorflow.keras.models import Model
from tensorflow.keras.optimizers import Adam
import os


def training_tumor(request):

    # -------------------------
    # Paths & Hyperparameters
    # -------------------------
    DATA_PATH = "media/brain_tumor_dataset"
    MODEL_PATH = "media/brain_tumor_model.h5"

    IMG_SIZE = (224, 224)
    BATCH_SIZE = 8        # LOW for CPU safety
    EPOCHS = 5            # Increase slowly if needed

    # -------------------------
    # Data Generators (CPU safe)
    # -------------------------
    datagen = ImageDataGenerator(
        rescale=1./255,
        validation_split=0.2,
        rotation_range=10,
        horizontal_flip=True
    )

    train_generator = datagen.flow_from_directory(
        DATA_PATH,
        target_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='categorical',
        subset='training'
    )

    val_generator = datagen.flow_from_directory(
        DATA_PATH,
        target_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='categorical',
        subset='validation'
    )

    # -------------------------
    # Model (Lightweight)
    # -------------------------
    base_model = MobileNetV2(
        weights='imagenet',
        include_top=False,
        input_shape=(224, 224, 3)
    )

    # Freeze base model (IMPORTANT for CPU)
    base_model.trainable = False

    x = base_model.output
    x = GlobalAveragePooling2D()(x)
    x = Dense(128, activation='relu')(x)
    output = Dense(2, activation='softmax')(x)

    model = Model(inputs=base_model.input, outputs=output)

    model.compile(
        optimizer=Adam(learning_rate=0.001),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )

    # -------------------------
    # Training
    # -------------------------
    history = model.fit(
        train_generator,
        validation_data=val_generator,
        epochs=EPOCHS
    )

    # -------------------------
    # Save Model (.h5)
    # -------------------------
    model.save(MODEL_PATH)

    # -------------------------
    # Prepare Epoch-wise Data
    # (NO template index issues)
    # -------------------------
    epoch_data = []

    for i in range(len(history.history['accuracy'])):
        epoch_data.append({
            'epoch': i + 1,
            'train_acc': round(history.history['accuracy'][i] * 100, 2),
            'val_acc': round(history.history['val_accuracy'][i] * 100, 2),
            'train_loss': round(history.history['loss'][i], 4),
            'val_loss': round(history.history['val_loss'][i], 4),
        })

    # -------------------------
    # Context for Template
    # -------------------------
    context = {
        'epoch_data': epoch_data,
        'final_train_acc': epoch_data[-1]['train_acc'],
        'final_val_acc': epoch_data[-1]['val_acc'],
        'model_path': MODEL_PATH
    }

    return render(request, 'users/training_tumor.html', context)

from django.shortcuts import render
from django.core.files.storage import FileSystemStorage
import tensorflow as tf
import numpy as np
from PIL import Image
import os


# Load model ONCE (important for performance)
MODEL_PATH = "media/brain_tumor_model.h5"
model = tf.keras.models.load_model(MODEL_PATH)

# Class labels (MUST match folder names)
CLASS_NAMES = ['no', 'yes']   # change if multi-class later


def predict_tumor(request):
    result = None
    confidence = None
    image_url = None

    if request.method == "POST" and request.FILES.get('image'):

        # -------------------------
        # Save uploaded image
        # -------------------------
        uploaded_image = request.FILES['image']
        fs = FileSystemStorage(location='media/uploads')
        filename = fs.save(uploaded_image.name, uploaded_image)
        image_path = fs.path(filename)
        image_url = fs.url(filename)

        # -------------------------
        # Load & preprocess image
        # -------------------------
        img = Image.open(image_path).convert('RGB')
        img = img.resize((224, 224))
        img_array = np.array(img) / 255.0
        img_array = np.expand_dims(img_array, axis=0)

        # -------------------------
        # Prediction
        # -------------------------
        predictions = model.predict(img_array)
        predicted_index = np.argmax(predictions)
        confidence = round(float(np.max(predictions)) * 100, 2)

        result = CLASS_NAMES[predicted_index]

    context = {
        'result': result,
        'confidence': confidence,
        'image_url': image_url
    }

    return render(request, 'users/predict_tumor.html', context)


def training_brain(request):
    import os
    import numpy as np
    import pandas as pd
    import tensorflow as tf
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense, Dropout
    from tensorflow.keras.preprocessing.image import ImageDataGenerator
    from sklearn.metrics import confusion_matrix
    import matplotlib.pyplot as plt
    import seaborn as sns
    from io import BytesIO
    import base64

    # Set image size and batch size
    img_size = (224, 224)
    batch_size = 32
    
    # Load age data
    age_df = pd.read_csv(r'media\Brain_tumor_MRI_Dataset\age.csv')
    
    # Organize data directories
    data_dir = r'media\Brain_tumor_MRI_Dataset'
    train_dir = os.path.join(data_dir, 'Training')
    test_dir = os.path.join(data_dir, 'Testing')
    
    # Image data generators
    tr_gen = ImageDataGenerator(rescale=1./255, validation_split=0.2)
    ts_gen = ImageDataGenerator(rescale=1./255)
    
    # Load training, validation, and test data
    gen_train = tr_gen.flow_from_directory(
        train_dir, target_size=img_size, class_mode='categorical', batch_size=batch_size, shuffle=True)
    
    gen_valid = tr_gen.flow_from_directory(
        train_dir, target_size=img_size, class_mode='categorical', batch_size=batch_size, subset='validation')
    
    gen_test = ts_gen.flow_from_directory(
        test_dir, target_size=img_size, class_mode='categorical', batch_size=batch_size, shuffle=False)
    
    # Model architecture
    input_layer = tf.keras.layers.Input(shape=(224, 224, 3))
    x = Conv2D(64, (3,3), activation='relu')(input_layer)
    x = MaxPooling2D((2, 2))(x)
    x = Conv2D(128, (3,3), activation='relu')(x)
    x = MaxPooling2D((2, 2))(x)
    x = Flatten()(x)
    x = Dense(256, activation='relu')(x)
    x = Dropout(0.3)(x)
    
    # Outputs
    classification_output = Dense(4, activation='softmax', name='classification')(x)
    age_output = Dense(1, activation='linear', name='age_estimation')(x)
    
    # Define and compile model
    model = tf.keras.Model(inputs=input_layer, outputs=[classification_output, age_output])
    model.compile(
        optimizer='adam',
        loss={'classification': 'categorical_crossentropy', 'age_estimation': 'mse'},
        metrics={'classification': 'accuracy', 'age_estimation': 'mae'}
    )
    
    # Train model
    history = model.fit(
        gen_train, epochs=5, validation_data=gen_valid, verbose=1,
        callbacks=[tf.keras.callbacks.EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True)]
    )
    
    # Save model
    model.save("Brain_age_Estimator_model.h5")
    
    # Evaluate model
    scores = model.evaluate(gen_test)
    
    # Predictions
    preds = model.predict(gen_test)
    y_pred_labels = np.argmax(preds[0], axis=1)
    y_pred_ages = preds[1]
    
    # Confusion matrix
    cm = confusion_matrix(gen_test.classes, y_pred_labels)
    labels = list(gen_train.class_indices.keys())
    
    # Plot confusion matrix
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=labels, yticklabels=labels)
    plt.xlabel('Predicted Label')
    plt.ylabel('True Label')
    cm_buffer = BytesIO()
    plt.savefig(cm_buffer, format='png')
    cm_buffer.seek(0)
    cm_image = base64.b64encode(cm_buffer.getvalue()).decode('utf-8')
    
    # Plot age estimation
    plt.figure()
    plt.hist(y_pred_ages, bins=20, color='blue', alpha=0.6, label='Predicted Ages')
    plt.xlabel('Age')
    plt.ylabel('Frequency')
    plt.title('Age Estimation Distribution')
    plt.legend()
    age_buffer = BytesIO()
    plt.savefig(age_buffer, format='png')
    age_buffer.seek(0)
    age_image = base64.b64encode(age_buffer.getvalue()).decode('utf-8')
    
    context = {
        'cm_image': cm_image,
        'age_image': age_image,
        'classification_accuracy': scores[3],  # Assuming classification accuracy is at index 3
        'age_mae': scores[4],  # Assuming age MAE is at index 4
    }
    
    return render(request, 'users/training_brain.html', context)

from django.shortcuts import render
import os
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing import image
from io import BytesIO
import base64
from PIL import Image
import matplotlib.pyplot as plt

def predict_brain(request):
    # Load trained model
    model = tf.keras.models.load_model(r"Brain_age_Estimator_model.h5")

    # Load and preprocess the uploaded image
    if request.method == 'POST' and request.FILES['image']:
        uploaded_image = request.FILES['image']
        img = Image.open(uploaded_image)
        img = img.resize((224, 224))  # Resize image to match model input
        img_array = np.array(img) / 255.0  # Rescale the image

        # Add batch dimension
        img_array = np.expand_dims(img_array, axis=0)

        # Make predictions
        preds = model.predict(img_array)
        classification_preds = np.argmax(preds[0], axis=1)  # Class prediction
        age_prediction = preds[1]  # Age prediction

        # Display classification prediction
        class_labels = ['glioma', 'meningioma', 'notumor', 'pituitary']  # Replace with your class names
        predicted_class = class_labels[classification_preds[0]]

        # Convert the predicted age to an integer between 1 and 100
        predicted_age = int(age_prediction[0][0] * 100)  # Scale to 100 and convert to integer
        predicted_age = min(max(predicted_age, 1), 100)  # Ensure it's between 1 and 100

        # Prepare results for display
        context = {
            'predicted_class': predicted_class,
            'predicted_age': predicted_age,
        }

        # Display the uploaded image
        img_buffer = BytesIO()
        img.save(img_buffer, format='PNG')
        img_buffer.seek(0)
        img_data = base64.b64encode(img_buffer.getvalue()).decode('utf-8')

        context['image_data'] = img_data

        return render(request, 'users/prediction_brain.html', context)

    return render(request, 'users/prediction_brain.html')
