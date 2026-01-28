from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Max
from .models import Activity, Tag


class ActivitiesListView(LoginRequiredMixin, TemplateView):
    """List all user activities"""
    template_name = 'activities/activities_list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        sort = self.request.GET.get('sort', 'custom')
        search = self.request.GET.get('q', '').strip()
        queryset = Activity.objects.filter(user=self.request.user, is_archived=False)

        if search:
            queryset = queryset.filter(name__icontains=search)

        if sort == 'alpha':
            queryset = queryset.order_by('name')
        elif sort == 'recent':
            queryset = queryset.order_by('-updated_at')
        else:
            queryset = queryset.order_by('sort_order', 'name')

        context['activities'] = queryset
        context['archived_activities'] = Activity.objects.filter(
            user=self.request.user, is_archived=True
        ).order_by('name')
        context['sort'] = sort
        context['search'] = search
        return context


class ActivitiesPickerView(LoginRequiredMixin, TemplateView):
    """Picker for activities with search and sorting."""
    template_name = 'activities/activity_picker.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        sort = self.request.GET.get('sort', 'recent')
        search = self.request.GET.get('q', '').strip()
        selected_id = self.request.GET.get('selected')
        queryset = Activity.objects.filter(user=self.request.user, is_archived=False)

        if search:
            queryset = queryset.filter(name__icontains=search)

        if sort == 'alpha':
            queryset = queryset.order_by('name')
        elif sort == 'custom':
            queryset = queryset.order_by('sort_order', 'name')
        else:
            queryset = queryset.order_by('-updated_at')

        context['activities'] = queryset
        context['recent_activities'] = Activity.objects.filter(
            user=self.request.user, is_archived=False
        ).order_by('-updated_at')[:5]
        context['sort'] = sort
        context['search'] = search
        context['selected_id'] = int(selected_id) if selected_id and selected_id.isdigit() else None
        return context


class ActivityCreateView(LoginRequiredMixin, TemplateView):
    """Create a new activity"""
    template_name = 'activities/activity_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = 'Create New Activity'
        return context

    def post(self, request, *args, **kwargs):
        name = request.POST.get('name')
        color = request.POST.get('color')
        icon = request.POST.get('icon')

        if name and color and icon:
            next_order = Activity.objects.filter(user=request.user).aggregate(Max('sort_order'))['sort_order__max']
            next_order = (next_order or 0) + 1
            Activity.objects.create(
                user=request.user,
                name=name,
                color=color,
                icon=icon,
                sort_order=next_order,
            )
            messages.success(request, 'Activity created successfully!')
            return redirect('activities:activities_list')

        messages.error(request, 'Name, color, and icon are required.')
        return render(request, self.template_name, {'form_title': 'Create New Activity'})


class ActivityEditView(LoginRequiredMixin, TemplateView):
    """Edit an existing activity"""
    template_name = 'activities/activity_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        activity_id = kwargs.get('pk')
        context['activity'] = get_object_or_404(Activity, id=activity_id, user=self.request.user)
        context['form_title'] = 'Edit Activity'
        return context

    def post(self, request, *args, **kwargs):
        activity = get_object_or_404(Activity, id=kwargs.get('pk'), user=request.user)
        name = request.POST.get('name')
        color = request.POST.get('color')
        icon = request.POST.get('icon')

        if name and color and icon:
            activity.name = name
            activity.color = color
            activity.icon = icon
            activity.save()
            messages.success(request, 'Activity updated successfully!')
            return redirect('activities:activities_list')

        messages.error(request, 'Name, color, and icon are required.')
        return render(request, self.template_name, {'activity': activity, 'form_title': 'Edit Activity'})


class ActivityDeleteView(LoginRequiredMixin, TemplateView):
    """Delete an activity"""
    template_name = 'activities/activity_confirm_delete.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        activity_id = kwargs.get('pk')
        context['activity'] = get_object_or_404(Activity, id=activity_id, user=self.request.user)
        return context

    def post(self, request, *args, **kwargs):
        activity_id = kwargs.get('pk')
        activity = get_object_or_404(Activity, id=activity_id, user=request.user)
        activity.is_archived = True
        activity.save()
        messages.success(request, 'Activity archived successfully!')
        return redirect('activities:activities_list')


class TagsListView(LoginRequiredMixin, TemplateView):
    """List all user tags"""
    template_name = 'activities/tags_list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        sort = self.request.GET.get('sort', 'custom')
        search = self.request.GET.get('q', '').strip()
        queryset = Tag.objects.filter(user=self.request.user)

        if search:
            queryset = queryset.filter(name__icontains=search)

        if sort == 'alpha':
            queryset = queryset.order_by('name')
        elif sort == 'recent':
            queryset = queryset.order_by('-updated_at')
        else:
            queryset = queryset.order_by('sort_order', 'name')

        context['tags'] = queryset
        context['sort'] = sort
        context['search'] = search
        return context


class TagsPickerView(LoginRequiredMixin, TemplateView):
    """Picker for tags with search and sorting."""
    template_name = 'activities/tag_picker.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        sort = self.request.GET.get('sort', 'recent')
        search = self.request.GET.get('q', '').strip()
        selected_id = self.request.GET.get('selected')
        queryset = Tag.objects.filter(user=self.request.user)

        if search:
            queryset = queryset.filter(name__icontains=search)

        if sort == 'alpha':
            queryset = queryset.order_by('name')
        elif sort == 'custom':
            queryset = queryset.order_by('sort_order', 'name')
        else:
            queryset = queryset.order_by('-updated_at')

        context['tags'] = queryset
        context['recent_tags'] = Tag.objects.filter(user=self.request.user).order_by('-updated_at')[:5]
        context['sort'] = sort
        context['search'] = search
        context['selected_id'] = int(selected_id) if selected_id and selected_id.isdigit() else None
        return context


class TagCreateView(LoginRequiredMixin, TemplateView):
    """Create a new tag"""
    template_name = 'activities/tag_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = 'Create New Tag'
        return context

    def post(self, request, *args, **kwargs):
        name = request.POST.get('name')
        color = request.POST.get('color')

        if name:
            next_order = Tag.objects.filter(user=request.user).aggregate(Max('sort_order'))['sort_order__max']
            next_order = (next_order or 0) + 1
            tag = Tag.objects.create(
                user=request.user,
                name=name,
                color=color,
                sort_order=next_order,
            )
            messages.success(request, 'Tag created successfully!')
            return redirect('activities:tags_list')

        messages.error(request, 'Name is required.')
        return render(request, self.template_name, {'form_title': 'Create New Tag'})


class TagEditView(LoginRequiredMixin, TemplateView):
    """Edit an existing tag"""
    template_name = 'activities/tag_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tag_id = kwargs.get('pk')
        context['tag'] = get_object_or_404(Tag, id=tag_id, user=self.request.user)
        context['form_title'] = 'Edit Tag'
        return context

    def post(self, request, *args, **kwargs):
        tag = get_object_or_404(Tag, id=kwargs.get('pk'), user=request.user)
        name = request.POST.get('name')
        color = request.POST.get('color')

        if name:
            tag.name = name
            tag.color = color
            tag.save()
            messages.success(request, 'Tag updated successfully!')
            return redirect('activities:tags_list')

        messages.error(request, 'Name is required.')
        return render(request, self.template_name, {'tag': tag, 'form_title': 'Edit Tag'})


class TagDeleteView(LoginRequiredMixin, TemplateView):
    """Delete a tag"""
    template_name = 'activities/tag_confirm_delete.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tag_id = kwargs.get('pk')
        context['tag'] = get_object_or_404(Tag, id=tag_id, user=self.request.user)
        return context

    def post(self, request, *args, **kwargs):
        tag_id = kwargs.get('pk')
        tag = get_object_or_404(Tag, id=tag_id, user=request.user)
        tag.delete()
        messages.success(request, 'Tag deleted successfully!')
        return redirect('activities:tags_list')


@login_required
def activity_reorder(request, pk, direction):
    activity = get_object_or_404(Activity, id=pk, user=request.user, is_archived=False)
    if direction == 'up':
        swap = Activity.objects.filter(
            user=request.user,
            is_archived=False,
            sort_order__lt=activity.sort_order,
        ).order_by('-sort_order').first()
    else:
        swap = Activity.objects.filter(
            user=request.user,
            is_archived=False,
            sort_order__gt=activity.sort_order,
        ).order_by('sort_order').first()

    if swap:
        activity.sort_order, swap.sort_order = swap.sort_order, activity.sort_order
        activity.save()
        swap.save()
        messages.success(request, 'Activity order updated.')
    else:
        messages.info(request, 'Activity is already at the edge.')

    return redirect('activities:activities_list')


@login_required
def tag_reorder(request, pk, direction):
    tag = get_object_or_404(Tag, id=pk, user=request.user)
    if direction == 'up':
        swap = Tag.objects.filter(
            user=request.user,
            sort_order__lt=tag.sort_order,
        ).order_by('-sort_order').first()
    else:
        swap = Tag.objects.filter(
            user=request.user,
            sort_order__gt=tag.sort_order,
        ).order_by('sort_order').first()

    if swap:
        tag.sort_order, swap.sort_order = swap.sort_order, tag.sort_order
        tag.save()
        swap.save()
        messages.success(request, 'Tag order updated.')
    else:
        messages.info(request, 'Tag is already at the edge.')

    return redirect('activities:tags_list')
