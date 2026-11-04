from django.shortcuts import render

def dashboard(request):
    return render(request, "adminPanel/dashboard.html")

def users(request):
    return render(request, "adminPanel/users.html")

def applications(request):
    return render(request, "adminPanel/applications.html")